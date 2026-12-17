# Graph Report - synery-graph  (2026-10-24)

## Corpus Check
- 103 files · ~56,866 words
- Verdict: corpus is large enough that graph structure adds value.
- Unclassified: 1 file(s) not represented in the graph (top: .css 1)

## Summary
- 964 nodes · 2723 edges · 54 communities (45 shown, 9 thin omitted)
- Extraction: 88% EXTRACTED · 12% INFERRED · 0% AMBIGUOUS · INFERRED: 315 edges (avg confidence: 0.91)
- Token cost: 0 input · 0 output

## Community Hubs (Navigation)
- Session
- test_visual_analytics.py
- guarded
- math
- answer.py
- Building
- useNavigator.ts
- Building3D.tsx
- Navigator.tsx
- Floorwise: talk to your building
- Lab.tsx
- chat.py
- session.py
- types.ts
- app.py
- lab.py
- Checks.tsx
- RouteGraph
- build.py
- model.py
- plan_route
- source_of
- solve
- chaos_test
- fw.py
- llm/__init__.py
- Constraints
- budget.py
- call
- interaction.py
- UX plan
- chat
- test_fix_and_worst_case.py
- test_route_output.py
- Ledger
- parser.py
- json
- ledger.py
- metamorphic.py
- solver.py
- Evaluation engine
- report.py
- AGENTS.md: how to work in this repository
- insight.py
- UX overhaul: audit and implementation record
- checks.py
- test_new_tool_schema_is_available_on_next_loop_step
- 001-deterministic-facts.md
- 002-three-routing-semantics.md
- 003-reconstruction-is-a-draft.md

## God Nodes (most connected - your core abstractions)
1. `Building` - 153 edges
2. `Session` - 65 edges
3. `Constraints` - 56 edges
4. `RouteGraph` - 40 edges
5. `plan_route()` - 35 edges
6. `Ledger` - 32 edges
7. `solve()` - 30 edges
8. `guarded()` - 30 edges
9. `make_tools()` - 28 edges
10. `ChatAgent` - 25 edges

## Surprising Connections (you probably didn't know these)
- `The one rule of the architecture` --references--> `QuerySpec`  [INFERRED]
  AGENTS.md → floorwise/agent/spec.py
- `How answers are computed` --references--> `QuerySpec`  [INFERRED]
  BENCHMARK.md → floorwise/agent/spec.py
- `Run` --references--> `value()`  [INFERRED]
  BENCHMARK.md → eval/metamorphic.py
- `Map of the code` --references--> `ChatAgent`  [INFERRED]
  AGENTS.md → floorwise/agent/chat.py
- `Map of the code` --references--> `Session`  [INFERRED]
  AGENTS.md → floorwise/agent/session.py

## Import Cycles
- None detected.

## Communities (54 total, 9 thin omitted)

### Community 0 - "Session"
Cohesion: 0.06
Nodes (24): run_scenario(), on_event(), main(), ask_once(), ChatAgent, relay(), main(), Session (+16 more)

### Community 1 - "test_visual_analytics.py"
Cohesion: 0.06
Nodes (41): compute(), _clean(), dispatch(), execute_spec(), _scope(), _subject(), WireQuery, parse_basic() (+33 more)

### Community 2 - "guarded"
Cohesion: 0.06
Nodes (51): Data facts agents get wrong, Benchmark, Challenge levels, Final implementation verification, Interaction (25 %), Known risks, Latest measured evidence, Status: what works, what is untested, what is missing (+43 more)

### Community 3 - "math"
Cohesion: 0.07
Nodes (18): clustered(), wilson(), _away(), guide(), _lead(), _length(), _names(), salient_landmark() (+10 more)

### Community 4 - "answer.py"
Cohesion: 0.09
Nodes (20): Run, analyse(), main(), main(), run(), answer(), answer_with_trace(), committed() (+12 more)

### Community 5 - "Building"
Cohesion: 0.12
Nodes (14): compute(), area(), point_in_space(), shared_boundary(), shared_wall_length(), stacked(), wall_midpoint(), wall_neighbours() (+6 more)

### Community 6 - "useNavigator.ts"
Cohesion: 0.11
Nodes (26): api, ApiError, chat(), ChatEvent, CheckSheet, json(), post(), readEvents() (+18 more)

### Community 7 - "Building3D.tsx"
Cohesion: 0.14
Nodes (25): assetStyle(), Building3D(), CameraActions(), cameraMemory, Ceiling(), COLORS, Doorways(), FitBuilding() (+17 more)

### Community 8 - "Navigator.tsx"
Cohesion: 0.17
Nodes (26): BuildDialog(), PATHS, Pictogram(), PlanView(), area(), categories(), centroid(), zoneOf() (+18 more)

### Community 9 - "Floorwise: talk to your building"
Cohesion: 0.08
Nodes (20): Benchmark run, How answers are computed, Self-check, Setup (once), Design, Capture, On-site checks, Three-minute demo and fallback (+12 more)

### Community 10 - "Lab.tsx"
Cohesion: 0.21
Nodes (21): FloorRail(), ago(), Compare(), configKey(), configText(), Dataset(), Lab(), Launcher() (+13 more)

### Community 11 - "chat.py"
Cohesion: 0.15
Nodes (4): as_json(), tool(), Tool, ToolFailure

### Community 12 - "session.py"
Cohesion: 0.13
Nodes (9): main_entrance(), Profile, FixProposal, _rooms_reachable_from(), smallest_fix(), Widening, test_no_width_fix_for_a_closed_lift(), test_verified_trolley_fix_does_not_mutate_then_can_be_applied() (+1 more)

### Community 13 - "types.ts"
Cohesion: 0.17
Nodes (18): flip(), Pin, Props, pts(), ZONE_FILL, Category, CATEGORY_RULES, Zone (+10 more)

### Community 14 - "app.py"
Cohesion: 0.19
Nodes (13): building(), building_dir(), buildings(), geometry_payload(), index(), load(), manifest(), search() (+5 more)

### Community 15 - "lab.py"
Cohesion: 0.15
Nodes (12): cancel(), checks(), compare(), dataset(), jobs(), Launch, launch(), run_detail() (+4 more)

### Community 16 - "Checks.tsx"
Cohesion: 0.14
Nodes (11): ErrorBoundary, ago(), CheckLine(), CheckRow, Checks(), History(), pct(), Sheet (+3 more)

### Community 17 - "RouteGraph"
Cohesion: 0.16
Nodes (9): Map of the code, Additional evidence: speed, fragility across the dataset, and the fix card, anchor(), RouteGraph, point_of(), errand(), polyline(), walking_segments() (+1 more)

### Community 18 - "build.py"
Cohesion: 0.13
Nodes (4): evaluate_floor(), poly(), paraphrases(), perturbations()

### Community 19 - "model.py"
Cohesion: 0.18
Nodes (4): compare_building(), use_kit_modules(), test_closure_router_matches_independent_official_implementation(), test_scene_compiler_cuts_only_the_nearest_wall_at_a_corner()

### Community 20 - "plan_route"
Cohesion: 0.19
Nodes (7): check(), footprint(), Leg, NoRoute, plan_route(), Route, route_preview()

### Community 21 - "source_of"
Cohesion: 0.23
Nodes (8): load_questions(), source_of(), correct(), main(), _slim(), building_at(), check(), main()

### Community 22 - "solve"
Cohesion: 0.21
Nodes (8): number(), space_label(), _check(), locate(), ops_count(), solve(), SolveError, _type()

### Community 23 - "chaos_test"
Cohesion: 0.27
Nodes (10): chaos_test(), WeakPoint, worst_case_reach(), reference_chaos(), small_buildings(), test_fast_chaos_equals_rebuild_per_element(), test_fast_chaos_respects_already_closed_elements(), test_largest_building_finishes_in_seconds() (+2 more)

### Community 24 - "fw.py"
Cohesion: 0.26
Nodes (10): check(), dev(), doctor(), load_env(), main(), run(), start(), submit() (+2 more)

### Community 25 - "llm/__init__.py"
Cohesion: 0.22
Nodes (7): timeout_s(), client(), info(), model_for(), provider_name(), ProviderInfo, parse()

### Community 26 - "Constraints"
Cohesion: 0.26
Nodes (9): Constraints, distances_to_exit(), is_proper_room(), is_room(), reachable_rooms_on_floor(), shared_walls_count(), step_free_reachable_count(), what_if_door() (+1 more)

### Community 27 - "budget.py"
Cohesion: 0.23
Nodes (6): add(), BudgetExceeded, check(), limit(), Conversation, call()

### Community 28 - "call"
Cohesion: 0.18
Nodes (12): call(), ChatBody, close(), CloseBody, door(), DoorBody, NewSession, route() (+4 more)

### Community 29 - "interaction.py"
Cohesion: 0.21
Nodes (8): calls_named(), check_avoid(), check_closed(), check_door_previewed_then_applied(), check_second_route_step_free(), Grade, judge(), Scenario

### Community 30 - "UX plan"
Cohesion: 0.15
Nodes (12): 2026-10-24 implementation update, Brief, Build order, Guidance and preview redesign (2026-10-24), Interaction protocol (agent plus UI), Layout: Benchmark Lab (`/lab`), Layout: Navigator, Principles (+4 more)

### Community 31 - "chat"
Cohesion: 0.20
Nodes (5): build_from_plans(), chat(), push(), work(), new_session()

### Community 32 - "test_fix_and_worst_case.py"
Cohesion: 0.25
Nodes (7): campus(), rooms_from(), space_id(), test_entrances_do_not_set_the_worst_case(), test_fix_reports_real_before_and_after_counts(), test_unverified_fix_carries_no_counters(), test_worst_case_reach_of_the_factory_is_the_office_lift()

### Community 33 - "test_route_output.py"
Cohesion: 0.27
Nodes (7): campus(), node_path(), route(), space_id(), test_answers_entry_carries_all_route_readings(), test_node_path_is_a_real_walk_through_the_route_graph(), test_space_path_is_the_node_path_without_door_nodes()

### Community 34 - "Ledger"
Cohesion: 0.53
Nodes (7): main(), main(), main(), main(), Ledger, main(), main()

### Community 35 - "parser.py"
Cohesion: 0.33
Nodes (5): building_at(), main(), make_parser(), _same(), resolve_spec_all()

### Community 37 - "ledger.py"
Cohesion: 0.25
Nodes (3): git_sha(), print_summary(), test_runs_in_same_second_never_overwrite_evidence()

### Community 38 - "metamorphic.py"
Cohesion: 0.39
Nodes (5): main(), raw(), same(), transform(), value()

### Community 39 - "solver.py"
Cohesion: 0.36
Nodes (4): building_at(), _compact(), main(), run()

### Community 40 - "Evaluation engine"
Cohesion: 0.29
Nodes (6): Evaluation engine, Planned additions, Protocol (from `reports/Indoor wayfinding agent UX.md`), Suites, UX overhaul verification (2026-10-24), Verified demo checks (2026-10-24)

### Community 41 - "report.py"
Cohesion: 0.43
Nodes (4): key(), kind_rates(), load(), main()

### Community 42 - "AGENTS.md: how to work in this repository"
Cohesion: 0.33
Nodes (5): AGENTS.md: how to work in this repository, Commands (everything goes through `fw`), Rules for changes, The one rule of the architecture, What this is

### Community 44 - "UX overhaul: audit and implementation record"
Cohesion: 0.40
Nodes (4): Evidence and limits, Human acceptance script, Question coverage, UX overhaul: audit and implementation record

### Community 45 - "checks.py"
Cohesion: 0.60
Nodes (3): Check, matches(), sheet()

### Community 46 - "test_new_tool_schema_is_available_on_next_loop_step"
Cohesion: 0.67
Nodes (3): test_new_tool_schema_is_available_on_next_loop_step(), exact_count(), load_tools()

## Knowledge Gaps
- **9 thin communities (<3 nodes) omitted from report** — run `graphify query` to explore isolated nodes.

## Suggested Questions
_Questions this graph is uniquely positioned to answer:_

- **Why does `Building` connect `Building` to `Session`, `test_visual_analytics.py`, `guarded`, `math`, `answer.py`, `chat.py`, `session.py`, `app.py`, `RouteGraph`, `build.py`, `model.py`, `plan_route`, `source_of`, `solve`, `chaos_test`, `llm/__init__.py`, `Constraints`, `interaction.py`, `test_fix_and_worst_case.py`, `test_route_output.py`, `Ledger`, `parser.py`, `json`, `metamorphic.py`, `solver.py`?**
  _High betweenness centrality (0.211) - this node is a cross-community bridge._
- **Are the 99 inferred relationships involving `Building` (e.g. with `Map of the code` and `analyse()`) actually correct?**
  _`Building` has 99 INFERRED edges - model-reasoned connections that need verification._
- **Should `Session` be split into smaller, more focused modules?**
  _Cohesion score 0.05661005661005661 - nodes in this community are weakly interconnected._
- **Why does `Session` connect `Session` to `test_visual_analytics.py`, `guarded`, `Building`, `chat.py`, `session.py`, `app.py`, `RouteGraph`, `model.py`, `plan_route`, `Constraints`, `call`, `interaction.py`, `chat`?**
  _High betweenness centrality (0.067) - this node is a cross-community bridge._
- **Are the 23 inferred relationships involving `Session` (e.g. with `Map of the code` and `run_scenario()`) actually correct?**
  _`Session` has 23 INFERRED edges - model-reasoned connections that need verification._
- **Should `test_visual_analytics.py` be split into smaller, more focused modules?**
  _Cohesion score 0.05727605727605728 - nodes in this community are weakly interconnected._
- **Why does `Constraints` connect `Constraints` to `Session`, `test_fix_and_worst_case.py`, `test_route_output.py`, `answer.py`, `metamorphic.py`, `session.py`, `lab.py`, `RouteGraph`, `model.py`, `plan_route`, `source_of`, `solve`, `chaos_test`?**
  _High betweenness centrality (0.029) - this node is a cross-community bridge._