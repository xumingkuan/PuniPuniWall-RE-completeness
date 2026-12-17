# Infinite PuniPuniWall: RE-completeness in the conflict-free model

## 1. Precise statement and scope

**Theorem.** Let PPW be the following abstract grid model. An instance is a finite description of an infinite grid over `.` (empty), `B` (box), `W` (elastic wall), `#` (fixed blocker), `P` (player), and a distinguished goal coordinate. Outside a finite prefix, the board has a finite-height, period-480 horizontal tail. A successful move is a finite force-propagation computation followed by simultaneous movement. A level is solved if a box occupies the goal coordinate after finitely many completed player moves. Then the solvability problem is RE-complete under computable many-one reductions. RE-hardness holds even when the player cannot change location, no object is destroyed, every reachable move has a finite conflict-free propagation, and the fixed input schedule `UDUD...` suffices.

This is a theorem about the abstract rules used by the supplied programs, not a claim that the original PuzzleScript implementation has been checked. In particular, the following semantics are explicit assumptions. Each force travels one cell per microstep. A box or player forwards the force in its incoming direction; an elastic wall forwards it into the two perpendicular directions; an empty cell or fixed blocker stops it. During a move, occupancy is held fixed until the force computation ends. A second force on an already visited occupied cell is forbidden in the conflict-free fragment. At the end, boxes and the player translate by one cell in their received direction if and only if their forward cell is empty or is vacated by another moving box/player moving in that same direction. The resulting destinations must be distinct. Walls do not move. These rules are sufficient for the reduction; no collision/destruction semantics are used. A completed move with conflicts can be defined as illegal for this fragment. If a fuller PPW rule set agrees on conflict-free moves, the same RE-hardness reduction applies to it. RE membership for that fuller model requires its completed moves to be effectively simulatable and its win test to be effective.

The input encoding is a finite dictionary of cells with `x < cut` and a dictionary for one period of width 480 for `x >= cut`, with unlisted cells empty. The period is repeated for arbitrarily large x. There is one player in the prefix and one distinguished goal coordinate. This finite representation is essential; no noncomputable infinite initial arrangement is assumed. Section 8 also gives a doubly-periodic-background formulation.

## 2. RE membership

For every finite action word over `U,D,L,R`, simulate its force computations one microstep at a time. The occupancy of each queried cell is computable from the finite initial description and a finite dictionary of changes. At any finite microstep the force frontier is finite. Once a propagation ends, its moving objects can be calculated from a finite set of affected cells. Thus every completed sequence can be checked effectively. Dovetail the simulations of all finite action words (a propagation on an arbitrary infinite board need not terminate). Accept as soon as one reaches the goal. This is a semidecision procedure; hence solvability belongs to RE.

## 3. Source machine and notation

Use the standard RE-complete halting problem for deterministic two-counter machines. A finite program has states `q=0,...,m-1`, initial state 0, and two counters in N. Instructions are

- `I(j,t)`: increment counter j, then go to t;
- `D(j,z,t)`: if counter j is zero go to z; otherwise decrement it and go to t;
- `H`: halt.

Initial counter values are finite integers. The standard universality theorem for Minsky machines gives RE-hardness of this halting problem. Our reduction need only be computable, not polynomial time in a binary encoding of the initial counter values. Every constructed level is encoded finitely.

The proof below is constructive: `ppw_unary_counter.py` gives the counter strip, `ppw_controller.py` gives the entire finite control region and its connections, and `ppw_infinite.py` compiles these coordinate formulas into an infinite board. The proof uses finite local checks for the counter strip; `ppw_periodic_certificate.py` reproduces them. The programs use only Python's standard library.

## 4. Elementary gates and a single-selected-column crossbar

### 4.1 The read/write bit

Coordinates are x to the right and y down. The following 5 by 7 block encodes 0 or 1. Rows are y=0,...,6, columns are x=0,...,4.

```
state 0    state 1
....W      ....W
BBBWB      BBBWB
..W.W      ..WBW
BBWB.      BBWB.
..WBW      ..W.W
BBBWB      BBBWB
....W      ....W
```

SET0 enters `(0,1)` from the west, SET1 enters `(0,5)`, and READ enters `(0,3)`. READ exits to the east at W `(4,0)` for state 1 or at W `(4,6)` for state 0. SET0 pushes the two vertical storage boxes down only if the upper position was occupied; SET1 is its mirror. The central W on READ branches to W `(2,2)` and `(2,4)`. Only the branch containing the mobile box at x=3 is transmitted to x=4 and then to its selected output. The lateral movement of the READ boxes is blocked by W; READ does not change the state. SET does not activate either read output. Each action visits each reached object at most once. The unused elastic-wall branches terminate in empty cells. A row of bits connected from each zero output to the next READ port selects the first 1. A finite one-hot bank therefore selects exactly one output; an infinite unary bank `0^n 1^infinity` selects index n.

### 4.2 A physical crossbar cell (not an XOR crossover)

A wire polyline is filled with B on its straight parts and W at every bend; a designated branching or terminating endpoint may also be W. Consider a square tile `[-12,19]^2`. Its vertical port V enters from the north at x=10 and exits south. Its horizontal port H enters from the east at y=7 and exits west. `C0` is just the two straight B lines crossing at `(10,7)`. `C1` consists of these four polylines (straight interiors B, bends W, endpoints W/B as in `cell`):

```
(10,-12) -> (10,-2) -> (6,-2) -> (6,0) -> (10,0) -> (10,19)
(6,0) -> (2,0) -> (2,3)
(19,7) -> (2,7) -> (2,3)
(2,3) -> (-2,3) -> (-2,7) -> (-12,7)
```

At V input, W `(6,0)` splits the signal into the continuing V path and, for C1, a new westbound H output. W `(2,3)` is entered vertically and sends the output west through the last polyline. At H input, the force passes across the unactivated vertical line at `(10,7)` and enters `(2,3)` from below via `(2,7)`. It produces the same westbound output, without activating V. In C0 the two paths are straight. The output behavior is:

| Tile | Active input | South output | West output |
|---|---|---|---|
| C0 | V | 1 | 0 |
| C0 | H | 0 | 1 |
| C1 | V | 1 | 1 |
| C1 | H | 0 | 1 |

Neither tile is required to handle V and H simultaneously. For each of these four cases the unused perpendicular outputs hit empty cells, all active branches are conflict-free, and no box moves when the downstream wire is terminated by a W. In C1 the V wire crosses only the *inactive incoming* part of H, whereas the H output generated by V follows a disjoint path from the fork. This is the key distinction from an arbitrary simultaneous crossover.

Tile an arbitrary finite binary matrix T by C0/C1, spacing neighboring tiles by 32. Columns carry V down, rows carry H left; terminate each V column below the matrix with W. Inject a force at the north port of exactly one column c. In each row r, C_{T[r,c]} activates the horizontal output iff T[r,c]=1. Every cell to its left can only receive H, and every cell to its right receives neither input. Thus no cell receives both inputs. Rows are distinct and do not interfere. The selected column's force therefore broadcasts precisely to the set of target rows with T[r,c]=1. Each output wire ends at a W (possibly inside the receiver), so the matrix and its connections do not move. This gives a reusable arbitrary finite one-hot-to-many-output decoder. Unlike arbitrary simultaneous routing, its correctness follows from the one-active-column invariant, without any assumption about the arrival times of the horizontal outputs.

## 5. The unbounded four-copy counter

For each counter, use four parallel infinite unary bit banks A_c,B_c,C_c,D_c, each representing `0^n 1^infinity` at a completed instruction. A tuple of integers describes the four unary boundaries. The four READ ports have fixed target connections:

| Read bank | First 1 at i | Write targets | Return |
|---|---:|---|---|
| A_c | i | SET0 B_c[i], C_c[i], D_c[i] | none |
| B_c | i | SET0 A_c[i-1], if i>0 | none |
| C_c | i | SET1 A_c[i-1], B_c[i-1], D_c[i-1], if i>0 | ZERO if i=0, NONZERO otherwise |
| D_c | i | SET1 C_c[i] | none |

The actual grid construction is `board(states)` in `ppw_unary_counter.py`. Its bit origins are `(30+240i, 40+100r)` for bank r=0,1,2,3. All routing polylines, branching endpoints, and return bus coordinates are given explicitly by that function. The interior pattern repeats every two indices (480 columns); only local writes involving an adjacent index and the left boundary differ. Four input ports are `(30,43),(30,143),(30,243),(30,343)`; output W terminals are `(-10,200)` (ZERO) and `(-10,-10)` (NONZERO). The input rows are empty to the left of their ports, and output terminals have a free vertical exit. The counter is operated by one READ at a time.

If all copies equal n, INC prepare reads A_c and makes `(n,n+1,n+1,n+1)`; INC commit reads B_c and makes `(n+1,n+1,n+1,n+1)`. DEC prepare reads C_c and, for `h=max(n-1,0)`, makes `(h,h,n,h)` with the correct zero/nonzero output. DEC commit reads D_c and makes `(h,h,h,h)`, including the zero case. Each phase is idempotent when repeated consecutively because it reads a bank it does not write and writes fixed bit values. In particular, a repeated DEC prepare still reports the *old* zero test; the C_c copy has not yet changed.

### Finite certificate for all n, not just a bounded test

The following splice argument is the unboundedness lemma for the actual coordinates. The supplied certificate runs the concrete force rules on all eight phase cases (prepare, repeat prepare, commit, repeat commit, for INC and DEC), for each n=0,...,7. For each case it uses N=n+6 counter cells and checks equality of the entire resulting board to the intended board, checks the return outputs, and checks that the reached cells end before the final two columns. The finite truncation agrees with the infinite construction at every visited cell and its neighbors: the only wires from a future module that can reach leftward are to the immediately preceding index, and the simulation leaves more than two modules of margin. Thus the truncation does not determine or limit the result.

For n=6 and n=7, consider the slab `[30+2*240,30+4*240)` of width 480. All relevant unary bits in and near this slab are zeros. Define a splice operation: insert one copy of the slab just to its right, translate the suffix by 480, and retain the prefix. Apply this same operation to the occupied-cell map, the directed force-visit map, and the moved-object map. The certificate checks the following for every phase case:

1. The spliced initial and final maps equal the independently generated maps for n+2 and N+2.
2. The actual force and movement maps for n+2 equal the spliced maps for n.
3. Inside the slab, the force graph is a disjoint union of directed trees, each entered by one edge on one side and exiting by one edge on the opposite side. Dead-end branches are allowed. Entry and exit have equal y coordinate. The set of directed crossing edges at the left and right boundary agrees under translation by 480. For DEC prepare at positive n there are two such through-trees (scan and return); otherwise there is one.
4. No visited box moves in the slab.

These are finite assertions over explicitly generated occupied cells. The code checks each assertion, not merely the final numerical value of the counter. There are 64 boundary/interior phase cases and 16 splice cases.

To see why this suffices, use the explicit periodic coordinate formulas: inserting any number of slabs at this cut leaves the same local tile pattern and translates the frontier and right suffix. Each newly inserted copy replaces a through-edge path by another copy of its finite through-tree, preserving the directions and endpoints. The crossing-edge equality permits this replacement repeatedly, and disjointness excludes newly introduced conflicts. All new side branches are the same finite terminating branches. The force trace remains finite and rooted at the chosen input, and outside the slab is the translated original trace. Hence it is the actual propagation, rather than only a proposed set of reached cells.

For movement, on a finite reached set the boolean predicate `moving(p)` is uniquely determined by

```
moving(p) <=> forward(p) is empty
              or forward(p) is an affected movable object
                 moving in the same direction as p.
```

The dependency chains strictly advance in one fixed direction until an empty cell or blocker, and the affected set is finite. Thus the equation is acyclic. The copied maps satisfy the same local equation at every added seam as at the already checked seam; all slab boxes remain fixed. The translated moved objects have the same distinct destinations as before. The intended final map is therefore preserved under arbitrary repetition. Every n>=6 is 6+2k or 7+2k, and the small n cases were explicitly checked. This proves the four counter transformations for every finite n on the infinite strip. No claim is based on extrapolating a performance experiment or on an unproved bound on the number of pushes.

## 6. Finite controller: exact grid construction and no-conflict argument

Let P_A be a one-hot bank of m bits (committed program state), P_B a one-hot bank of m+1 bits (prepared instruction, with a special initial NOP state), and F a bank containing one zero/nonzero bit for every conditional instruction, plus two unused flags for uniformity. Each flag is assigned to one of the two counters. Use three physical crossbar matrices U, D, and R from Section 4.

- U is selected by P_A. Its selected column writes all P_B bits to the one-hot encoding of the current instruction. For INC it also activates A_c of the chosen counter; for DEC it activates C_c; for H it activates the goal box. No P_A bit is written.
- R has four possible sources (counter 0/1, ZERO/NONZERO). Only a selected DEC prepare can trigger it, and the return is unique. Its selected column writes the flag of every conditional instruction involving that counter, to 0 for ZERO or 1 for NONZERO. It does not read flags.
- D is selected by P_B. An INC state selects its column directly. A DEC state first reads the corresponding flag, which selects one of two distinct D columns. D writes all P_A bits to the one-hot successor and activates the appropriate counter commit (B_c for INC; D_c for DEC, including zero). For NOP it only writes initial state 0; for H it only writes H. No P_B or F bit is written.

Every SET target is driven on precisely one of its two SET inputs, never both. This follows from the one-hot invariant and the column truth tables, including the flag writes. The control state and branch flag are stored in ordinary PPW cells, not in a simulator-side instruction scheduler.

### Grid coordinates and separation

Here is the coordinate construction used by `MachineBoard.build`; it is valid for a program of any finite size. Let f be the number of conditional instructions plus two. Use spacing 32 for matrix tiles. The three finite bit banks have x origin 0 and y origins

```
a_i = -1850 - 32(m-1) + 32i,  i=0,...,m-1
b_i =  1000 + 64i,             i=0,...,m
f_i =  b_m + 64 + 32 ceil(f/4) + 64i,  i=0,...,f-1
```

P_A uses the original bit, P_B and F use its horizontal mirror. P_A and P_B use READ-zero connections: for bit origin y and following origin z, with sign s=+1 for P_A and -1 for P_B, connect the polyline `(4s,y+6),(12s,y+6),(12s,y+16),(-12s,y+16),(-12s,z+3),(0,z+3)`. The one-hot output is the other W at `(4s,y)`. With a one-hot bank, the scan visits only the prefix through the selected bit.

Set `u=64+32 ceil(f/8)`, `d=-80-4f`, and let `u_r=u+7+32r`. The U matrix is placed by the transform `(x,y)->(u+y,a_last+10-x)` of the canonical matrix, with its source columns reversed. A source input lies on the horizontal line of the corresponding P_A one output. U outputs go down from y=-1828. Its rows, in increasing x, are: both SET ports of each P_B bit in increasing y order; 2f unused rows reserved for the F write lanes; the four counter prepare ports; and the goal port. For the D matrix use `(x,y)->(d-y,990+x)` with source rows on the 32-grid starting at b_0=1000. D outputs go up from y=978. Its rows, in decreasing x, are the four counter commit ports followed by the P_A SET ports in reverse y order. Unused source columns have no input wire.

The R matrix has transformation `(x,y)->(u_{2(m+1)+2f-1}+7-y,106-x)`. Its four source inputs are at y=0,32,64,96, and its downward outputs at y=118 have exactly the reserved F-write x coordinates. Its source and target indices are reversed as required by the transformation. The 2f reserved U rows are all zero, so no U output competes for those lanes.

The write wires to P_B and F travel vertically down at their designated x coordinates, then turn west at the target SET row (y+1 or y+5). These x coordinates increase with the target y coordinate. Thus any two active write wires have disjoint paths: an earlier, closer-in-x vertical wire has already ended above a later horizontal wire, and the earlier horizontal wire never reaches the later x coordinate. The P_A writes travel up then east, with x increasing as target y increases; the same argument with directions reversed applies. READ scan paths can cross inactive SET wires, and SET wires can cross inactive READ scan paths, only through straight B cells. The SET rows are separated from the READ row by two cells, and the scan bends are at y+6, y+16 and the next y+3, so no crossing uses a bend. The bit truth table handles the immediate port contacts. P_B's writes are completed in rows above every F target; the R outputs use further-right x lanes. Thus simultaneous U writes to P_B and R writes to F never cross.

For each conditional instruction with flag index i, the P_B one-output path goes from `(-4,b_q)` to `(-24-4i,b_q)`, down to `g_i=b_m+24+4i`, across to `(24+4i,g_i)`, down to `(24+4i,f_i+3)`, and left into `(0,f_i+3)`. These detours stay between the D matrix and the B/F banks, in the gap after P_B and before F. Indeed `-24-4i > d+12`, `24+4i < u+7`, and `b_m+6 < g_i < f_0`. Distinct detours have lane separation at least 4. A selected detour does not cross the preceding active P_B scan: its first vertical leg is to the left of x=-12, and its horizontal traverse is below the entire P_B bank. Its final leg enters F from the right; the flag's selected output goes left. For each flag, output 1 directly feeds the D input at y=f_i, and output 0 follows `(-4,f_i+6),(-12,f_i+6),(-12,f_i+32)` and then west to the D input at y=f_i+32. These two paths are mutually exclusive, and lie below the detour traverse. Different flag origins are 64 apart. Nonconditional and NOP P_B outputs go directly left to D. Crossings between distinct source paths or between these detours and B/F write lanes are exclusively activated; they are straight B/B intersections and are separated from bends by the stated lane and row spacings.

Both counter strips extend to the right of `c=u_last+160+8f`, and are vertically mirrored and translated to y origins -1200 and -700. Their finite-height bands do not overlap. A counter's external READ ports are at y=`cy-43`, `cy-143`, `cy-243`, `cy-343`; the counter's ZERO and NONZERO W exits are at `(c-10,cy-200)` and `(c-10,cy+10)`. The U and D request lanes travel vertically down/up to the chosen input row and then east into the counter. In U the request lanes are to the right of every B/F write lane; in D they are to the right of every A write lane. Thus the one active request never crosses a coactive write. The counter certificate checks that the external input rows are free at the left boundary of the strip. The output W terminals have free vertical exits. For return source j=0,1,2,3, connect its terminal `(p_x,p_y)` down four cells, left to `c-34-8j`, down to y=32j, and west into R. Both possible return y coordinates for a counter are strictly below that counter's DEC prepare request row; return wires move down from there, not up across the active request. Return lanes are farther right than every U column and do not intersect an active B write lane. Only one return can occur. The R matrix is below both counter bands and above the player; its inputs are approached from the right. The counter output leads therefore do not reactivate a request or another return. The other counter is inactive.

The player is at `(0,500)` with fixed blockers at `(-1,500),(1,500)` and elastic walls above and below. The upper W sends force to the leftmost occupied x minus 20, then up to the first P_A READ row and east into it. The lower W sends force to `u_last+40`, then down to the first P_B READ row and west into it. The upper path crosses only inactive D write lanes and the lower path crosses only inactive U/R lanes. These outer paths are separated from all active source detours. The unused output of each player wall faces empty space. The two horizontal actions terminate at fixed blockers; the player cannot move in any direction.

Finally the last U row runs down to the W at `(u_last,-1550)` with a B immediately to its east and empty goal at `(u_last+2,-1550)`. Only an H column of U activates it. The W separates the movable goal box from the matrix wire, and the first activation shifts that B exactly one cell east. Repeated H inputs cannot move it farther because the adjacent cell has become empty. This goal branch is in a separate lane above the counter strips.

These are all connections between the components. Inside a matrix the single-column lemma handles the only simultaneous fan-out. The coordinates separate all coactive external wires into distinct routes: monotone writes, one request, at most one return, one selected READ path, and one player input. At any remaining geometric intersection, one of the two routes is inactive; the straight-cell intersection forwards force only along the activated route. Bend/terminal wall outputs have only their indicated wire neighbor(s), except the explicitly permitted local dead-end branches. This follows from the row offsets of the bit ports and scan, the at-least-four spacing of detour/return lanes, the 32 tile and write lane spacing, and the separated y bands above. In particular, no general simultaneous crossover is needed. Each active component's fixed wire chains end in a W or fixed blocker, and each local SET's movable chain is confined to its own bit. The only additional moving box is the designated goal box. The finite routing therefore realizes the three matrices' port behavior using the same force rules as the counter certificate. Its construction is uniform in m and f; no search over placements or numerical simulation of the source machine is required to generate it.

## 7. Simulation invariant, soundness and completeness

At a completed simulated instruction let the four copies of each counter agree, and let P_A encode the next machine instruction. Initially P_A=0, P_B=NOP, both counters are initialized to their given values, flags may be zero, goal is empty. A DOWN before the first UP is the NOP commit, and leaves this state unchanged.

From any committed state, UP reads P_A without changing it. It records the prepared instruction in P_B and applies exactly the prepare transformation of that instruction to the chosen counter. For conditional instructions it also sets the flag to the predicate on the original counter. This is the pending state. Further consecutive UP inputs are idempotent: they read the same committed instruction and the same unchanged source copy of the counter, and write the same destination values and flags. HALT, if selected, sets the goal and is also idempotent. A following DOWN reads P_B and the appropriate flag without changing them, commits exactly the counter update and writes the correct successor into P_A. It returns to a committed state. Further consecutive DOWN inputs are idempotent because they read the same P_B/flag and the same unchanged commit-source copy. This invariant follows for every finite player action word by induction; LEFT and RIGHT are identities.

**Completeness.** If M halts after t ordinary instructions, `(UD)^t U` performs those instructions and activates the goal. Every step terminates on the infinite board: the selected unary index is finite and the return, if any, travels only from that index back to the finite controller.

**Soundness.** If any player action word reaches the goal, remove L/R, discard initial D repetitions, and contract consecutive identical actions. Prior to winning the resulting word alternates U/D starting with U. By the invariant each U/D pair is exactly one legal machine instruction, and the only goal-writing column is a U column selected by H. Hence M reached a halting state. There is no shortcut from a player-accessible area to the goal because the player is stationary and all four actions are covered by the invariant.

The map `(M,initial counters) -> infinite PPW board` is effective: generate the finite controller and a finite prefix containing the finite unary-zero initial segments, then one period of the all-one tail. Thus `HALT_2COUNTER <=_m PPW-SOLVABILITY`. Combining with Section 2 proves RE-completeness. The result also proves RE-hardness for the deterministic alternating input trajectory; arbitrary player choices are unnecessary.

## 8. Optional stronger input representation: doubly periodic background

The same construction can be represented as a doubly periodic two-dimensional background plus finitely many changes. Extend the horizontal period-480 tail to negative x as well. Choose a vertical period larger than the entire finite height of the constructed board plus at least four empty rows, and repeat that background vertically. In the one vertical band containing the controller, replace the background on the finite rectangle from sufficiently far left of every controller cell up to the tail cutoff by the actual finite prefix, including its empty cells. Leave at least two completely empty columns at the left edge of that rectangle. The unwanted left-infinite tail cannot contact any force in the active region across this empty gap. Other vertical copies are separated by empty rows and also cannot be reached. The player and goal are finite modifications, not periodic. All reachable computations inside the active band are identical. Consequently the RE-hardness is not an artifact of allowing an arbitrary infinite board as input; a genuine finite periodic-background description suffices.

## 9. Reproduction and checks

Run from the directory containing the supplied scripts:

```bash
python ppw_controller.py
python ppw_periodic_certificate.py
python ppw_infinite.py
python ppw_infinite.py --audit ppw_example_program.json
python ppw_infinite.py --compile ppw_example_program.json --output example_board.json
python ppw_infinite.py --run ppw_example_board.json --actions UDUDUDUDUDU
```

The JSON program notation uses `I,counter,successor`, `D,counter,zero_successor,nonzero_successor`, or `H` in each list, with zero-based program indices and counter numbers. The example first increments both counters, alternately decrements them, and halts on a zero test. Its complete winning schedule is five U/D pairs followed by U. The compiled JSON contains actual occupied-cell coordinates and one periodic tile, not an abstract circuit description. The infinite simulator queries repeated tiles on demand and stores changes sparsely; it has no right boundary and no preselected maximum counter value. Its oracle independently updates the abstract counter-machine state, and comparison checks every finite changed cell, not only the goal or counter values.

Checks executed during construction include the four local crossbar cases, 65 selected-column matrix cases, the 64 counter phase cases and 16 periodic splice cases, full finite controller runs (including a 16-instruction example), four actual infinite-board runs totaling 215 moves (including a counter advancing beyond the initial prefix and first periodic tile, up to 24), and a 160-move all-state audit for the five-state example. The tests are supporting evidence for the uniform controller construction. The counter's unboundedness follows from the finite splice certificate and induction above, not from the largest tested value. The controller's uniformity follows from its coordinate construction and the single-column/routing argument; sample tests are not an exhaustive verification of all finite programs by themselves.

**Limitations:** This is a computer-assisted constructive proof for the stated conflict-free abstraction, with a finite local certificate and a hand-proved layout/induction argument. It is not a proof assistant formalization and does not validate the original game's parser, object interactions, movement implementation, actual win condition or support for infinite maps. If the original rules disagree even on conflict-free moves, transfer requires revisiting the affected gadgets. No claim is made that any particular fixed finite level is undecidable, nor that the finite-board PSPACE upper bound is a PSPACE-hardness proof.
