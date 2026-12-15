from gurobipy import *


# PDDL+ car domain planner using Gurobi

def X(x):
    """Value of a variable, or of a constant that replaced one (rounded: no -0.00)."""
    return round(x.X if hasattr(x, "X") else float(x), 9) + 0.0


def car_planning(
        T=50,                    
        dt=1.0,                  
        up_limit=1.0,            
        down_limit=-1.0,         
        goal_distance=30.0,      
        explode_a=1.0,           
        explode_v=100.0,         
        t_max=50.0,              
        model_event=None,        
        output_flag=1,
):
    # initial: (upLimit == 1) and (downLimit + 1 == 0)
    if up_limit != 1.0 or down_limit != -1.0:
        raise ValueError("formula 'initial' fixes upLimit == 1 and downLimit == -1")

    EPS = 1e-4               


    # Bounds 

    A_MAX = max(up_limit, -down_limit)
    A_SPAN = up_limit - down_limit
    V_UB = up_limit * dt * (T - 1)               
    V_LB = down_limit * dt * (T - 1)
    V_ABS = max(V_UB, -V_LB)
    D_UB = V_UB * dt * (T - 1)
    D_LB = V_LB * dt * (T - 1)
    RT_UB = dt * (T - 1)

    
    event_possible = (V_UB >= explode_v and up_limit >= explode_a)
    if model_event is None:
        model_event = event_possible

    #Model

    m = Model("CarPlanning_STL_TwoPhase")
    m.setParam("OutputFlag", output_flag)

    #Variables

    
    a = m.addVars(T, lb=down_limit, ub=up_limit, vtype=GRB.CONTINUOUS, name="acceleration")

    
    goal = m.addVars(T, vtype=GRB.BINARY, name="goal")

    action_accelerate = m.addVars(T, vtype=GRB.BINARY, name="action_accelerate")
    action_decelerate = m.addVars(T, vtype=GRB.BINARY, name="action_decelerate")
    action_stop = m.addVars(T, vtype=GRB.BINARY, name="action_stop")

    
    v = {0: 0.0}
    d = {0: 0.0}
    for t in range(1, T):
        v[t] = m.addVar(lb=V_LB, ub=V_UB, vtype=GRB.CONTINUOUS, name=f"velocity[{t}]")
        d[t] = m.addVar(lb=D_LB, ub=D_UB, vtype=GRB.CONTINUOUS, name=f"displacement[{t}]")

    if model_event:
        rt = {0: 0.0}
        for t in range(1, T):
            rt[t] = m.addVar(lb=0, ub=RT_UB, vtype=GRB.CONTINUOUS, name=f"running_time[{t}]")
        running = m.addVars(T, vtype=GRB.BINARY, name="running")
        engine_blown = m.addVars(T, vtype=GRB.BINARY, name="engine_blown")
        explosion = m.addVars(T, vtype=GRB.BINARY, name="explosion")
        a_ge = m.addVars(T, vtype=GRB.BINARY, name="acceleration_ge_explode_a")
        v_ge = m.addVars(T, vtype=GRB.BINARY, name="velocity_ge_explode_v")
    else:
        
        rt = {t: t * dt for t in range(T)}
        running = {t: 1.0 for t in range(T)}
        engine_blown = {t: 0.0 for t in range(T)}
        explosion = {t: 0.0 for t in range(T)}

    
    a_process = {0: 0.0}
    goal_process = {0: 0.0}
    running_process = {0: 1.0}
    engine_blown_process = {0: 0.0}
    for t in range(1, T):
        a_process[t] = a[t - 1]
        goal_process[t] = goal[t - 1]
        running_process[t] = running[t - 1]
        engine_blown_process[t] = engine_blown[t - 1]

    v_process, d_process, rt_process = v, d, rt

    #Initial

    for t in range(1, T):

        if not model_event:
            
            m.addConstr(v[t] == v[t - 1] + a[t - 1] * dt, name=f"moving_v[{t}]")
            m.addConstr(d[t] == d[t - 1] + v[t - 1] * dt, name=f"moving_d[{t}]")

        else:
            proc = running[t - 1]
            Mv = dt * A_MAX                     
            Md = dt * V_ABS                     
            Mi = V_UB - V_LB                    
            Mj = D_UB - D_LB

            
            m.addConstr(v[t] - v[t - 1] - a[t - 1] * dt <= Mv * (1 - proc), name=f"moving_v_hi[{t}]")
            m.addConstr(v[t] - v[t - 1] - a[t - 1] * dt >= -Mv * (1 - proc), name=f"moving_v_lo[{t}]")
            
            m.addConstr(v[t] - v[t - 1] <= Mi * proc, name=f"idle_v_hi[{t}]")
            m.addConstr(v[t] - v[t - 1] >= -Mi * proc, name=f"idle_v_lo[{t}]")

            m.addConstr(d[t] - d[t - 1] - v[t - 1] * dt <= Md * (1 - proc), name=f"moving_d_hi[{t}]")
            m.addConstr(d[t] - d[t - 1] - v[t - 1] * dt >= -Md * (1 - proc), name=f"moving_d_lo[{t}]")
            m.addConstr(d[t] - d[t - 1] <= Mj * proc, name=f"idle_d_hi[{t}]")
            m.addConstr(d[t] - d[t - 1] >= -Mj * proc, name=f"idle_d_lo[{t}]")

            m.addConstr(rt[t] == rt[t - 1] + dt * proc, name=f"moving_rt[{t}]")

    #Mutual exclusion for actions

    for t in range(T):
        m.addConstr(
            action_accelerate[t] + action_decelerate[t] + action_stop[t] + goal_process[t] <= 1,
            name=f"ME_actions_and_no_action_after_goal[{t}]")

        if model_event:
            m.addConstr(
                action_accelerate[t] + action_decelerate[t] + action_stop[t] + explosion[t] <= 1,
                name=f"ME_event_priority[{t}]")

    #Accelerate Action

    for t in range(T):
        
        m.addConstr(a_process[t] <= up_limit - EPS * action_accelerate[t], name=f"acl_pre_limit[{t}]")

        if model_event:
            m.addConstr(action_accelerate[t] <= running_process[t], name=f"acl_pre_running[{t}]")

    #Decelerate Action

    for t in range(T):
        m.addConstr(a_process[t] >= down_limit + EPS * action_decelerate[t], name=f"dcl_pre_limit[{t}]")

        if model_event:
            m.addConstr(action_decelerate[t] <= running_process[t], name=f"dcl_pre_running[{t}]")

    #Update Semantics
    for t in range(T):

        if not model_event:
            m.addConstr(a[t] == a_process[t] + action_accelerate[t] - action_decelerate[t],
                        name=f"upd_acceleration[{t}]")

        else:
            Ma = 2 * A_MAX
            m.addConstr(a[t] - a_process[t] - action_accelerate[t] + action_decelerate[t] <= Ma * explosion[t],
                        name=f"upd_acceleration_hi[{t}]")
            m.addConstr(a[t] - a_process[t] - action_accelerate[t] + action_decelerate[t] >= -Ma * explosion[t],
                        name=f"upd_acceleration_lo[{t}]")

    #Stop Action

    for t in range(T):
        
        m.addConstr(v_process[t] <= EPS + V_ABS * (1 - action_stop[t]), name=f"stp_pre_v0_hi[{t}]")
        m.addConstr(v_process[t] >= -EPS - V_ABS * (1 - action_stop[t]), name=f"stp_pre_v0_lo[{t}]")

        
        m.addConstr(d_process[t] >= goal_distance - (goal_distance - D_LB) * (1 - action_stop[t]),
                    name=f"stp_pre_dist[{t}]")

        
        if model_event:
            m.addConstr(engine_blown_process[t] <= 1 - action_stop[t], name=f"stp_pre_not_blown[{t}]")

        
        m.addConstr(goal[t] == goal_process[t] + action_stop[t], name=f"upd_goal[{t}]")

    #event_engine Explode

    if model_event:

        for t in range(T):

            
            m.addConstr(a_process[t] >= explode_a - (explode_a - down_limit) * (1 - a_ge[t]),
                        name=f"a_ge_on[{t}]")
            m.addConstr(a_process[t] <= (explode_a - EPS) + max(0.0, up_limit - explode_a + EPS) * a_ge[t],
                        name=f"a_ge_off[{t}]")

            
            m.addConstr(v_process[t] >= explode_v - (explode_v - V_LB) * (1 - v_ge[t]), name=f"v_ge_on[{t}]")
            m.addConstr(v_process[t] <= (explode_v - EPS) + max(0.0, V_UB - explode_v + EPS) * v_ge[t],
                        name=f"v_ge_off[{t}]")

            
            m.addConstr(explosion[t] <= running_process[t], name=f"expl_needs_running[{t}]")
            m.addConstr(explosion[t] <= a_ge[t], name=f"expl_needs_a[{t}]")
            m.addConstr(explosion[t] <= v_ge[t], name=f"expl_needs_v[{t}]")
            m.addConstr(explosion[t] >= running_process[t] + a_ge[t] + v_ge[t] - 2, name=f"expl_forced[{t}]")

            
            m.addConstr(a[t] <= A_MAX * (1 - explosion[t]), name=f"expl_a0_hi[{t}]")
            m.addConstr(a[t] >= -A_MAX * (1 - explosion[t]), name=f"expl_a0_lo[{t}]")

            
            m.addConstr(running[t] == running_process[t] - explosion[t], name=f"upd_running[{t}]")
            m.addConstr(engine_blown[t] == engine_blown_process[t] + explosion[t], name=f"upd_blown[{t}]")

    #Goal Constraints

    m.addConstr(quicksum(action_stop[t] for t in range(T)) >= 1, name="goal_eventually")

    if RT_UB > t_max:
        for t in range(T):
            m.addConstr(rt[t] <= t_max + 1e-4 + (RT_UB - t_max) * (1 - action_stop[t]),
                        name=f"goal_time[{t}]")

    #Objective

    if model_event:
        Z = m.addVar(lb=0, ub=RT_UB, vtype=GRB.CONTINUOUS, name="goal_time")
        for t in range(T):
            m.addConstr(Z >= rt[t] - RT_UB * (1 - action_stop[t]), name=f"goal_time_def[{t}]")
        goal_time = Z
    else:
        goal_time = quicksum(rt[t] * action_stop[t] for t in range(T))

    action_weight = dt / (4.0 * T)

    m.setObjective(
        goal_time
        + action_weight * quicksum(
            action_accelerate[t] + action_decelerate[t] + action_stop[t] for t in range(T)
        ),
        GRB.MINIMIZE
    )

    #optimize

    m.optimize()

    #Result

    result = {"status": m.status, "plan": [], "makespan": None}

    if m.status == GRB.OPTIMAL:

        
        t_goal = next(t for t in range(T) if goal[t].X > 0.5)

        print()
        print("=" * 130)
        print("OPTIMAL PDDL+ PLAN FOUND")
        print("=" * 130)

        print(
            f"{'t':>3} "
            f"{'a_prev':>8} "
            f"{'v_proc':>9} "
            f"{'d_proc':>9} "
            f"{'rt_proc':>9} "
            f"{'action':>12} "
            f"{'a_post':>8} "
            f"{'v_post':>9} "
            f"{'d_post':>9} "
            f"{'rt_post':>9} "
            f"{'goal':>6} "
            f"{'blown':>7}"
        )

        print("-" * 130)

        for t in range(t_goal + 1):

            actions = []

            if action_accelerate[t].X > 0.5:
                actions.append("accelerate")

            if action_decelerate[t].X > 0.5:
                actions.append("decelerate")

            if action_stop[t].X > 0.5:
                actions.append("stop")

            if X(explosion[t]) > 0.5:
                actions.append("EXPLOSION")

            if not actions:
                actions.append("initial" if t == 0 else "waiting")

            action_name = ",".join(actions)

            print(
                f"{t:3d} "
                f"{X(a_process[t]):8.2f} "
                f"{X(v_process[t]):9.2f} "
                f"{X(d_process[t]):9.2f} "
                f"{X(rt_process[t]):9.2f} "
                f"{action_name:>12} "
                f"{X(a[t]):8.2f} "
                f"{X(v[t]):9.2f} "
                f"{X(d[t]):9.2f} "
                f"{X(rt[t]):9.2f} "
                f"{goal[t].X:6.0f} "
                f"{X(engine_blown[t]):7.0f}"
            )

        if t_goal < T - 1:
            print(f"{'':>3} rows t={t_goal + 1}..{T - 1}: after the goal (the formulas let the car keep moving; "
                  f"not part of the plan)")

        print("-" * 130)

        print(f"Final running time (goal time) = {X(rt[t_goal]):.4f}")
        print(f"Objective (time + tiny action-count tie-break) = {m.ObjVal:.6f}")

        print()
        print("Goal witness:")
        print(
            f"  t = {t_goal}, "
            f"running_time = {X(rt[t_goal]):.4f}, "
            f"goal = {goal[t_goal].X:.0f}, "
            f"engine_blown = {X(engine_blown[t_goal]):.0f}"
        )

        print()
        print("Action timestamps:")

        for t in range(t_goal + 1):

            if action_accelerate[t].X > 0.5:
                print(
                    f"  t={t}: ACCELERATE, "
                    f"a-={X(a_process[t]):.2f}, "
                    f"a+={a[t].X:.2f}, "
                    f"runningTime={X(rt[t]):.2f}"
                )

            if action_decelerate[t].X > 0.5:
                print(
                    f"  t={t}: DECELERATE, "
                    f"a-={X(a_process[t]):.2f}, "
                    f"a+={a[t].X:.2f}, "
                    f"runningTime={X(rt[t]):.2f}"
                )

            if action_stop[t].X > 0.5:
                print(
                    f"  t={t}: STOP, "
                    f"v={X(v_process[t]):.6f}, "
                    f"d={X(d_process[t]):.6f}, "
                    f"engineExplode={X(explosion[t]):.2f}, "
                    f"runningTime={X(rt[t]):.2f}"
                )

            if X(explosion[t]) > 0.5:
                print(
                    f"  t={t}: ENGINE EXPLOSION, "
                    f"v={X(v_process[t]):.2f}, "
                    f"a-={X(a_process[t]):.2f}, "
                    f"a+={a[t].X:.2f}, "
                    f"runningTime={X(rt[t]):.2f}"
                )

        #plan
        plan = []
        for t in range(t_goal + 1):
            if action_accelerate[t].X > 0.5:
                plan.append((X(rt[t]), "accelerate"))
            if action_decelerate[t].X > 0.5:
                plan.append((X(rt[t]), "decelerate"))
            if action_stop[t].X > 0.5:
                plan.append((X(rt[t]), "stop"))

        print()
        print("PLAN")
        for rt_t, name in plan:
            print(f"  {rt_t:7.2f}: ({name})")
        print(f"  makespan = {X(rt[t_goal]):.2f}")

        print()
        print("=" * 130)

        result["plan"] = plan
        result["makespan"] = X(rt[t_goal])

    elif m.status == GRB.INFEASIBLE:

        print()
        print("=" * 80)
        print("MODEL IS INFEASIBLE")
        print("=" * 80)

        print()
        print("Computing IIS...")

        m.computeIIS()

        m.write("car_planner_infeasible.ilp")

        print("IIS written to: car_planner_infeasible.ilp")

        print()
        print("Conflicting constraints (named after the formula they encode):")

        for c in m.getConstrs():

            if c.IISConstr:
                print(" ", c.ConstrName)

    else:

        print()
        print("=" * 80)
        print("NO OPTIMAL SOLUTION FOUND")
        print("=" * 80)

        print("Gurobi status:", m.status)

    return result


#Run

if __name__ == "__main__":
    car_planning()
