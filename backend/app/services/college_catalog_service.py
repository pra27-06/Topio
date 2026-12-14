"""Multi-College Delhi B.Tech / Engineering Syllabus Catalog (GGSIPU, DTU, NSUT, IGDTUW, IIITD, NITD, IITD).

Powers the University -> Branch -> Semester -> Subject -> Unit cascading selector
in College Mode and tags shared cache entries by college/unit so classmates get instant Rs. 0 hits.
"""

from __future__ import annotations

from typing import Any


COLLEGE_CATALOG: list[dict[str, Any]] = [
    {
        "university_code": "GGSIPU",
        "university_name": "GGSIPU (IP University)",
        "city": "New Delhi",
        "branches": [
            {
                "branch_code": "CSE",
                "branch_name": "Computer Science & Engineering",
                "semesters": [
                    {
                        "semester": 1,
                        "subjects": [
                            {
                                "subject_code": "BS-103",
                                "subject_name": "Applied Mathematics I",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Calculus & Mean Value Theorems",
                                        "topics": "Successive differentiation, Leibnitz theorem, Rolle's theorem, Lagrange & Cauchy mean value theorems, Taylor's & Maclaurin's series, Indeterminate forms (L'Hospital rule), Curvature, Evolutes & Involutes.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Matrices & Linear Algebra",
                                        "topics": "Elementary row transformations, Echelon form, Rank of matrix, Consistency of linear systems, Eigenvalues & Eigenvectors, Cayley-Hamilton theorem, Diagonalization, Quadratic forms.",
                                    },
                                    {
                                        "unit_code": "Unit-3",
                                        "unit_title": "Unit 3: Partial Differentiation & Multivariable Calculus",
                                        "topics": "Euler's theorem on homogeneous functions, Total derivatives, Jacobians, Taylor's series in two variables, Maxima & Minima, Lagrange multipliers.",
                                    },
                                    {
                                        "unit_code": "Unit-4",
                                        "unit_title": "Unit 4: Multiple Integrals & Vector Calculus",
                                        "topics": "Double & triple integrals, Change of order of integration, Beta & Gamma functions, Gradient, Divergence, Curl, Green's, Stokes' & Gauss Divergence theorems.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "BS-105",
                                "subject_name": "Applied Physics I",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Interference & Diffraction",
                                        "topics": "Coherence, Division of wavefront & amplitude, Thin films, Newton's rings, Michelson interferometer, Fraunhofer single/double/N-slit diffraction grating, Resolving power.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Polarization, Lasers & Optical Fibers",
                                        "topics": "Nicol prism, Double refraction, Half & quarter wave plates, Optical activity, Einstein A & B coefficients, Ruby/He-Ne lasers, Numerical aperture & step/graded index optical fibers.",
                                    },
                                    {
                                        "unit_code": "Unit-3",
                                        "unit_title": "Unit 3: Quantum Mechanics",
                                        "topics": "Planck's law, Compton effect, de Broglie waves, Heisenberg uncertainty principle, Schrodinger time-independent & dependent wave equations, Particle in 1D box & tunneling.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "ES-107",
                                "subject_name": "Electrical Science",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: DC Circuits & Network Theorems",
                                        "topics": "KVL, KCL, Mesh & Nodal analysis, Superposition, Thevenin's, Norton's, and Maximum Power Transfer theorems, Star-Delta transformations.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: AC Single-Phase & Three-Phase Circuits",
                                        "topics": "RMS & Average values, Phasors, Series/Parallel RLC circuits, Resonance, Q-factor, Star/Delta 3-phase power measurements.",
                                    },
                                    {
                                        "unit_code": "Unit-3",
                                        "unit_title": "Unit 3: Transformers & Electrical Machines",
                                        "topics": "Single-phase transformer EMF equation, Equivalent circuit, OC/SC tests, Efficiency & Regulation, DC motors/generators & 3-phase induction motor principles.",
                                    },
                                ],
                            },
                        ],
                    },
                    {
                        "semester": 2,
                        "subjects": [
                            {
                                "subject_code": "BS-104",
                                "subject_name": "Applied Mathematics II",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Complex Analysis & Cauchy Theorems",
                                        "topics": "Analytic functions, Cauchy-Riemann equations, Harmonic conjugates, Conformal mapping, Bilinear transforms, Cauchy integral theorem & formula, Taylor/Laurent series, Residues.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Differential Equations (ODEs)",
                                        "topics": "Higher-order linear ODEs with constant coefficients, Complementary function & particular integral, Cauchy-Euler equations, Method of variation of parameters.",
                                    },
                                    {
                                        "unit_code": "Unit-3",
                                        "unit_title": "Unit 3: Laplace Transforms",
                                        "topics": "First/second shifting theorems, Transforms of derivatives & integrals, Unit step & Dirac delta functions, Convolution theorem, Solving ODEs using Laplace transforms.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "ES-102",
                                "subject_name": "Programming in C",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: C Fundamentals, Control Flow & Functions",
                                        "topics": "Data types, operators, precedence, branching, loops, call by value vs reference, recursion, storage classes (auto, static, extern, register).",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Arrays, Pointers, Structures & File Handling",
                                        "topics": "1D/2D arrays, pointer arithmetic, dynamic memory (malloc/calloc/realloc/free), structures, unions, bit fields, fopen/fread/fwrite/fprintf.",
                                    },
                                ],
                            },
                        ],
                    },
                    {
                        "semester": 3,
                        "subjects": [
                            {
                                "subject_code": "ES-201",
                                "subject_name": "Computational Methods",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Approximation, Errors & Roots of Equations",
                                        "topics": "Floating-point representation, absolute/relative/percentage errors, error propagation, Bisection, Regula-Falsi, Secant, Fixed-point iteration, Newton-Raphson (rate of convergence = 2, multiple roots), Muller's method.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Interpolation & Curve Fitting",
                                        "topics": "Finite differences (forward, backward, central), Newton's forward & backward interpolation, Gauss, Stirling & Bessel central difference formulas, Lagrange & Newton divided difference interpolation, Least-squares regression.",
                                    },
                                    {
                                        "unit_code": "Unit-3",
                                        "unit_title": "Unit 3: Numerical Differentiation, Integration & Linear Systems",
                                        "topics": "Differentiation using forward/backward/divided differences, Trapezoidal rule, Simpson's 1/3 & 3/8 rules, Boole/Weddle rules, Gauss Quadrature, Gauss Elimination with pivoting, LU Decomposition (Crout/Doolittle), Gauss-Jacobi & Gauss-Seidel iterations.",
                                    },
                                    {
                                        "unit_code": "Unit-4",
                                        "unit_title": "Unit 4: Numerical Solution of ODEs & PDEs",
                                        "topics": "Picard's successive approximation method, Taylor series method, Euler & Modified Euler (Heun), Runge-Kutta 2nd & 4th order (RK4), Predictor-Corrector (Milne's method with (y1,y2,y3) starters & Adams-Bashforth-Moulton), Classification of PDEs, Parabolic (1D Heat FTCS & Crank-Nicolson), Elliptic (Laplace 5-point formula & Liebmann iteration), Hyperbolic (1D Wave equation).",
                                    },
                                ],
                            },
                            {
                                "subject_code": "CIC-205",
                                "subject_name": "Discrete Mathematics",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Sets, Relations, Functions & Lattices",
                                        "topics": "Power sets, equivalence relations, partitions, POSETs, Hasse diagrams, Lattices, Bounded/Distributive/Complemented lattices, Boolean Algebra & K-map simplification.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Propositional & Predicate Logic + Recurrence Relations",
                                        "topics": "Tautologies, normal forms (CNF, DNF, PCNF, PDNF), rules of inference, quantifiers, Mathematical induction, Generating functions, Linear homogeneous & non-homogeneous recurrence relations.",
                                    },
                                    {
                                        "unit_code": "Unit-3",
                                        "unit_title": "Unit 3: Algebraic Structures & Group Theory",
                                        "topics": "Semigroups, Monoids, Groups, Abelian groups, Subgroups, Cosets, Lagrange's theorem, Cyclic groups, Normal subgroups, Rings, Integral domains & Fields.",
                                    },
                                    {
                                        "unit_code": "Unit-4",
                                        "unit_title": "Unit 4: Graph Theory",
                                        "topics": "Graph isomorphism, planar graphs, Euler's formula, Eulerian & Hamiltonian paths/circuits, Graph coloring & chromatic number, Trees & spanning trees.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "CIC-209",
                                "subject_name": "Data Structures",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Arrays, Linked Lists & Stacks/Queues",
                                        "topics": "Asymptotic notations, Sparse matrices, Row/Column major address calculation, Singly/Doubly/Circular/Header linked lists, Stacks, Infix-to-Postfix & evaluation, Circular queues, DEQUE & Priority Queues.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Trees, BST, AVL, M-Way & B/B+ Trees",
                                        "topics": "Binary tree traversals (Preorder/Inorder/Postorder reconstruction), Threaded BT, BST insertion/deletion, AVL rotations (LL, RR, LR, RL), M-way search trees, B-tree order-m insertion/deletion & B+ trees.",
                                    },
                                    {
                                        "unit_code": "Unit-3",
                                        "unit_title": "Unit 3: Searching, Sorting & Hashing",
                                        "topics": "Linear & Binary search complexity, Bubble, Insertion, Selection, Shell, Quick Sort, Merge Sort, Heap Sort, External sorting (Natural, Balanced, Polyphase), Hash functions & collision resolution (Chaining, Linear/Quadratic Probing, Double Hashing).",
                                    },
                                    {
                                        "unit_code": "Unit-4",
                                        "unit_title": "Unit 4: Graphs, Traversals & Shortest Paths",
                                        "topics": "Adjacency matrix & list representations, BFS & DFS traversals, Topological sort, Minimum Spanning Tree (Prim's & Kruskal's algorithms), Dijkstra & Floyd-Warshall shortest paths.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "CIC-211",
                                "subject_name": "Object-Oriented Programming with C++",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: OOP Paradigm, Classes, Functions & Constructors",
                                        "topics": "OOP benefits, Classes & Objects, inline functions, function overloading, friend functions, static members, constructors (default, parameterized, copy) & destructors.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Operator Overloading, Inheritance & Polymorphism",
                                        "topics": "Unary & binary operator overloading, Single/Multiple/Multilevel/Hybrid inheritance, diamond problem & virtual base classes, Virtual functions, abstract classes, templates & exception handling.",
                                    },
                                ],
                            },
                        ],
                    },
                    {
                        "semester": 4,
                        "subjects": [
                            {
                                "subject_code": "CIC-206",
                                "subject_name": "Theory of Computation",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Finite Automata & Regular Expressions",
                                        "topics": "DFA, NFA, epsilon-NFA to DFA subset construction, Moore & Mealy machines, Arden's theorem, Pumping lemma for regular languages, Myhill-Nerode theorem.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Context-Free Grammars & Pushdown Automata",
                                        "topics": "CFG derivations, parse trees, ambiguity, CNF & GNF simplification, PDA acceptance by final state/empty stack, Pumping lemma for CFLs.",
                                    },
                                    {
                                        "unit_code": "Unit-3",
                                        "unit_title": "Unit 3: Turing Machines & Undecidability",
                                        "topics": "Deterministic/Non-deterministic TM, Multi-tape TM, Chomsky Hierarchy, Halting problem, Rice's theorem, P, NP, NP-Complete problems.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "CIC-210",
                                "subject_name": "Database Management Systems (DBMS)",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: ER Model, Relational Algebra & SQL",
                                        "topics": "ANSI-SPARC architecture, ER/EER diagrams, Relational Algebra (select, project, join, division), Tuple/Domain Relational Calculus, SQL DDL/DML/joins/nested queries/views.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Functional Dependencies & Normalization",
                                        "topics": "Armstrong's axioms, closure of attributes, candidate keys, lossless join & dependency preservation, 1NF, 2NF, 3NF, BCNF, 4NF/5NF.",
                                    },
                                    {
                                        "unit_code": "Unit-3",
                                        "unit_title": "Unit 3: Transactions, Concurrency Control & Indexing",
                                        "topics": "ACID properties, conflict/view serializability, precedence graph, 2PL, Timestamp ordering, Deadlock prevention, ARIES recovery, B+ tree indexing.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "CIC-212",
                                "subject_name": "Computer Organization & Architecture (COA)",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Register Transfer, Arithmetic & Control Unit",
                                        "topics": "Bus/Memory transfers, Booth's multiplication, Restoring/Non-restoring division, IEEE-754 floating point, Instruction cycle, Hardwired vs Microprogrammed control.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Pipelining, Memory Hierarchy & I/O",
                                        "topics": "Instruction pipelining hazards (structural, data, control), Cache mapping (Direct, Associative, Set-associative), Hit ratio, Virtual memory, DMA & Interrupt I/O.",
                                    },
                                ],
                            },
                        ],
                    },
                    {
                        "semester": 5,
                        "subjects": [
                            {
                                "subject_code": "CIC-303",
                                "subject_name": "Design & Analysis of Algorithms (DAA)",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Recurrences, Divide & Conquer & Greedy",
                                        "topics": "Master theorem, substitution & recursion tree, Strassen's matrix multiplication, Fractional knapsack, Job sequencing, Huffman coding, Optimal merge patterns.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Dynamic Programming, Backtracking & Branch-and-Bound",
                                        "topics": "Matrix chain multiplication, LCS, 0/1 Knapsack, Bellman-Ford, N-Queens, Graph coloring, Travelling Salesman Problem, KMP & Rabin-Karp string matching.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "CIC-305",
                                "subject_name": "Operating Systems (OS)",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Processes, CPU Scheduling & Synchronization",
                                        "topics": "Process states, PCB, Threads, FCFS, SJF, SRTF, Priority, Round Robin, Multilevel queues, Critical section, Semaphores, Mutex, Producer-Consumer, Dining Philosophers, Banker's deadlock avoidance.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Memory Management, Virtual Memory & Disk Scheduling",
                                        "topics": "Paging, TLB, Segmentation, Page replacement (FIFO, Optimal, LRU), Thrashing, File allocation, Disk scheduling (FCFS, SSTF, SCAN, C-SCAN, LOOK).",
                                    },
                                ],
                            },
                            {
                                "subject_code": "CIC-307",
                                "subject_name": "Computer Networks",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: OSI/TCP-IP, Data Link Layer & MAC",
                                        "topics": "Error detection (CRC, Hamming code), Flow control (Stop-and-Wait, Go-Back-N, Selective Repeat), ALOHA, CSMA/CD, Ethernet IEEE 802.3.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Network & Transport Layers",
                                        "topics": "IPv4 subnetting & CIDR, Distance vector & Link state routing (OSPF, BGP), TCP congestion control (AIMD, Slow start, Fast retransmit), UDP, DNS, HTTP.",
                                    },
                                ],
                            },
                        ],
                    },
                    {
                        "semester": 6,
                        "subjects": [
                            {
                                "subject_code": "CIC-302",
                                "subject_name": "Compiler Design",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Lexical & Syntax Analysis (LL/LR Parsers)",
                                        "topics": "Phases of compiler, Lexical tokens, Left recursion/factoring, FIRST & FOLLOW sets, LL(1) parser, SLR(1), CLR(1), LALR(1) parsing tables.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: SDT, Intermediate Code & Optimization",
                                        "topics": "Syntax-Directed Definitions (S-attributed & L-attributed), Three-address code (Quadruples, Triples), Basic blocks, DAG, Loop optimization & register allocation.",
                                    },
                                ],
                            },
                        ],
                    },
                ],
            },
            {
                "branch_code": "AIML",
                "branch_name": "AI & Machine Learning / AIDS",
                "semesters": [
                    {
                        "semester": 3,
                        "subjects": [
                            {
                                "subject_code": "ES-201",
                                "subject_name": "Computational Methods",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Roots of Equations & Error Analysis",
                                        "topics": "Floating-point errors, Bisection, Regula-Falsi, Secant, Newton-Raphson, Rate of convergence.",
                                    },
                                    {
                                        "unit_code": "Unit-4",
                                        "unit_title": "Unit 4: Numerical ODEs & PDEs",
                                        "topics": "Picard, Taylor, Euler, Modified Euler, RK4, Milne & Adams Predictor-Corrector, Heat (Parabolic), Laplace (Elliptic 5-point + Liebmann), Wave (Hyperbolic) PDEs.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "CIC-209",
                                "subject_name": "Data Structures",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Linear Structures, Linked Lists, Stacks & Queues",
                                        "topics": "Arrays, Sparse matrices, Singly/Doubly/Circular lists, Infix-to-Postfix, Circular queue, DEQUE.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Trees, AVL, B-Trees & Graphs",
                                        "topics": "Binary tree traversals, BST, AVL rotations, B/B+ trees, BFS, DFS, Prim's, Kruskal's MST, Dijkstra.",
                                    },
                                ],
                            },
                        ],
                    },
                    {
                        "semester": 5,
                        "subjects": [
                            {
                                "subject_code": "AIML-301",
                                "subject_name": "Machine Learning",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Supervised Learning, Regression & SVMs",
                                        "topics": "Bias-variance tradeoff, Gradient descent, Linear & Logistic regression, Regularization (L1/L2), Decision trees (ID3/GINI), Random forests, SVM margins & Kernel trick.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Unsupervised Learning & Neural Networks",
                                        "topics": "K-Means, Hierarchical clustering, DBSCAN, PCA dimensionality reduction, Perceptron, Backpropagation, Activation functions, ROC-AUC.",
                                    },
                                ],
                            },
                        ],
                    },
                ],
            },
            {
                "branch_code": "ECE",
                "branch_name": "Electronics & Communication (ECE)",
                "semesters": [
                    {
                        "semester": 3,
                        "subjects": [
                            {
                                "subject_code": "ECC-207",
                                "subject_name": "Digital Logic & Computer Design",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Boolean Algebra, K-Maps & Combinational Logic",
                                        "topics": "2/3/4/5-variable K-Maps, Quine-McCluskey minimization, Adders, Subtractors, MUX, DEMUX, Encoders, Decoders.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Sequential Circuits, Flip-Flops & Counters",
                                        "topics": "SR, JK, D, T Flip-Flops, Shift registers, Synchronous & Asynchronous counters, Finite State Machines (Mealy & Moore).",
                                    },
                                ],
                            },
                            {
                                "subject_code": "ECC-205",
                                "subject_name": "Signals & Systems",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: LTI Systems, Fourier & Laplace Analysis",
                                        "topics": "Impulse response, Convolution integral/sum, CTFT & DTFT properties, Sampling theorem, ROC & Poles/Zeros in Laplace & Z-Transform.",
                                    },
                                ],
                            },
                        ],
                    },
                ],
            },
            {
                "branch_code": "IT",
                "branch_name": "Information Technology (IT)",
                "semesters": [
                    {
                        "semester": 3,
                        "subjects": [
                            {
                                "subject_code": "ES-201",
                                "subject_name": "Computational Methods",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Roots & Errors",
                                        "topics": "Bisection, Regula-Falsi, Secant, Newton-Raphson, Rate of convergence.",
                                    },
                                    {
                                        "unit_code": "Unit-4",
                                        "unit_title": "Unit 4: ODEs & PDEs",
                                        "topics": "Picard, Euler, Modified Euler, RK4, Milne, Adams-Bashforth-Moulton, Heat, Laplace & Wave PDEs.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "CIC-209",
                                "subject_name": "Data Structures",
                                "units": [
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Trees & Graphs",
                                        "topics": "Traversals, BST, AVL rotations, B/B+ trees, Sorting, Hashing, BFS/DFS, Prim's/Kruskal's.",
                                    },
                                ],
                            },
                        ],
                    },
                ],
            },
            {
                "branch_code": "MAE",
                "branch_name": "Mechanical & Automation Engineering",
                "semesters": [
                    {
                        "semester": 3,
                        "subjects": [
                            {
                                "subject_code": "MAC-203",
                                "subject_name": "Thermodynamics & Fluid Mechanics",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: First & Second Laws of Thermodynamics + Entropy",
                                        "topics": "First law for closed & open systems (SFEE), Carnot, Clausius inequality, Entropy generation, Exergy, Otto/Diesel/Rankine cycles.",
                                    },
                                ],
                            },
                        ],
                    },
                ],
            },
        ],
    },
    {
        "university_code": "DTU",
        "university_name": "DTU (Delhi Technological University)",
        "city": "New Delhi",
        "branches": [
            {
                "branch_code": "CSE",
                "branch_name": "Computer Science / Software Engineering (CO/SE)",
                "semesters": [
                    {
                        "semester": 3,
                        "subjects": [
                            {
                                "subject_code": "CO201",
                                "subject_name": "Data Structures",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Asymptotic Analysis, Linked Lists, Stacks & Queues",
                                        "topics": "Recurrence analysis, arrays, circular/doubly linked lists, stack infix/postfix conversion, circular queues & DEQUE.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Balanced Trees, Graphs & Hashing",
                                        "topics": "BST, AVL rotations, Red-Black & B-Trees, Tries, Heap sort, Quick/Merge sort, Open addressing hashing, BFS/DFS/MST.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "CO203",
                                "subject_name": "Discrete Structures",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Logic, Relations, Groups & Graph Theory",
                                        "topics": "Predicate logic, POSETs, Hasse diagrams, Recurrence relations, Groups, Rings, Planar graphs & Coloring.",
                                    },
                                ],
                            },
                        ],
                    },
                    {
                        "semester": 4,
                        "subjects": [
                            {
                                "subject_code": "CO202",
                                "subject_name": "Database Management Systems",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Relational Algebra, SQL, Normalization & Transactions",
                                        "topics": "ER diagrams, Relational calculus, 1NF..BCNF, Conflict serializability, 2PL, B+ tree indexing.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "CO204",
                                "subject_name": "Operating Systems",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: CPU Scheduling, Deadlocks & Virtual Memory",
                                        "topics": "FCFS/SJF/RR, Semaphores, Banker's algorithm, Paging, Page replacement (LRU/Optimal), Disk scheduling.",
                                    },
                                ],
                            },
                        ],
                    },
                ],
            },
            {
                "branch_code": "ECE",
                "branch_name": "Electronics & Communication",
                "semesters": [
                    {
                        "semester": 3,
                        "subjects": [
                            {
                                "subject_code": "EC201",
                                "subject_name": "Analog & Digital Electronics",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: BJT/MOSFET Amplifiers & Op-Amps",
                                        "topics": "Diode clippers/clampers, BJT biasing & h-parameter small-signal model, MOSFET saturation region, Op-Amp inverting/non-inverting & differentiator/integrator.",
                                    },
                                ],
                            },
                        ],
                    },
                ],
            },
        ],
    },
    {
        "university_code": "NSUT",
        "university_name": "NSUT (Netaji Subhas University of Technology)",
        "city": "New Delhi",
        "branches": [
            {
                "branch_code": "CSE",
                "branch_name": "Computer Science & Engineering (CSE/CSAI/CSDS)",
                "semesters": [
                    {
                        "semester": 3,
                        "subjects": [
                            {
                                "subject_code": "CSCC201",
                                "subject_name": "Data Structures & Algorithms",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Arrays, Linked Lists, Stacks, Queues & Trees",
                                        "topics": "Asymptotic complexity, sparse matrices, doubly/circular lists, AVL trees, B-Trees, Heaps, Priority queues.",
                                    },
                                    {
                                        "unit_code": "Unit-2",
                                        "unit_title": "Unit 2: Graphs, Greedy, DP & Shortest Paths",
                                        "topics": "BFS/DFS, Topological sort, Prim/Kruskal MST, Dijkstra, Bellman-Ford, Floyd-Warshall, Dynamic Programming.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "MATH-NS3",
                                "subject_name": "Scientific Computing & Numerical Methods",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Nonlinear Roots, Interpolation, Integration & ODEs/PDEs",
                                        "topics": "Newton-Raphson, Lagrange interpolation, Simpson's 1/3 & 3/8, RK4, Milne's Predictor-Corrector, Finite Difference PDEs.",
                                    },
                                ],
                            },
                        ],
                    },
                    {
                        "semester": 5,
                        "subjects": [
                            {
                                "subject_code": "CSCC301",
                                "subject_name": "Operating Systems & Computer Networks",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Process Synchronization, Paging & TCP/IP",
                                        "topics": "Mutex, Semaphores, Banker's deadlock avoidance, Virtual memory paging, IPv4 CIDR, TCP congestion control.",
                                    },
                                ],
                            },
                        ],
                    },
                ],
            },
        ],
    },
    {
        "university_code": "IGDTUW",
        "university_name": "IGDTUW (Indira Gandhi Delhi Technical University for Women)",
        "city": "New Delhi",
        "branches": [
            {
                "branch_code": "CSE",
                "branch_name": "CSE / CSE-AI / IT",
                "semesters": [
                    {
                        "semester": 3,
                        "subjects": [
                            {
                                "subject_code": "BCS-201",
                                "subject_name": "Data Structures",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Linear Structures, Trees & Graph Algorithms",
                                        "topics": "Linked lists, Stack postfix evaluation, AVL trees, B-trees, Sorting (Quick/Merge/Heap), Hashing, BFS/DFS/MST.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "BAS-201",
                                "subject_name": "Numerical & Statistical Methods",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Numerical Analysis, ODEs & Probability Distributions",
                                        "topics": "Bisection, Newton-Raphson, Gauss Elimination, Lagrange interpolation, Trapezoidal/Simpson, RK4, Normal/Poisson/Binomial distributions.",
                                    },
                                ],
                            },
                        ],
                    },
                ],
            },
        ],
    },
    {
        "university_code": "IIITD",
        "university_name": "IIIT-Delhi (Indraprastha Institute of Information Technology)",
        "city": "New Delhi",
        "branches": [
            {
                "branch_code": "CSE",
                "branch_name": "CSE / CSAM / CSD / CSAI",
                "semesters": [
                    {
                        "semester": 2,
                        "subjects": [
                            {
                                "subject_code": "CSE102",
                                "subject_name": "Data Structures & Algorithms",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Complexity, Balanced BSTs, Heaps & Graph Algorithms",
                                        "topics": "Master theorem, amortized analysis, AVL/Red-Black trees, Union-Find DSU, Topological sort, Dijkstra, Bellman-Ford, DP.",
                                    },
                                ],
                            },
                        ],
                    },
                    {
                        "semester": 3,
                        "subjects": [
                            {
                                "subject_code": "CSE231",
                                "subject_name": "Operating Systems",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Concurrency, Virtual Memory & File Systems",
                                        "topics": "POSIX threads, locks, condition variables, MLFQ scheduling, multi-level page tables, page replacement, ext4/inode design.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "CSE202",
                                "subject_name": "Fundamentals of Database Management Systems",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Relational Design, B+ Trees & Query Optimization",
                                        "topics": "BCNF/3NF decomposition, SQL windows & CTEs, B+ Tree split/merge, ARIES logging & strict 2PL.",
                                    },
                                ],
                            },
                        ],
                    },
                ],
            },
        ],
    },
    {
        "university_code": "NITD",
        "university_name": "NIT Delhi (National Institute of Technology Delhi)",
        "city": "New Delhi",
        "branches": [
            {
                "branch_code": "CSE",
                "branch_name": "Computer Science / ECE",
                "semesters": [
                    {
                        "semester": 3,
                        "subjects": [
                            {
                                "subject_code": "CSB201",
                                "subject_name": "Data Structures & Algorithms",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Asymptotic Bounds, Trees, Hashing & Graphs",
                                        "topics": "Linked lists, Stack/Queue applications, BST, AVL rotations, B-trees, Heap/Quick/Merge sort, Chaining & Probing hashing, BFS/DFS/MST.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "MAB201",
                                "subject_name": "Computational & Numerical Methods",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Nonlinear Solvers, Numerical Calculus & ODEs/PDEs",
                                        "topics": "Newton-Raphson, LU factorization, Gauss-Seidel, Lagrange/Newton interpolation, Simpson rules, RK4, Milne's & Laplace/Heat PDEs.",
                                    },
                                ],
                            },
                        ],
                    },
                ],
            },
        ],
    },
    {
        "university_code": "IITD",
        "university_name": "IIT Delhi (Indian Institute of Technology Delhi)",
        "city": "New Delhi",
        "branches": [
            {
                "branch_code": "CSE",
                "branch_name": "Computer Science & Engineering / Mathematics & Computing",
                "semesters": [
                    {
                        "semester": 2,
                        "subjects": [
                            {
                                "subject_code": "MTL100",
                                "subject_name": "Calculus, Linear Algebra & Differential Equations",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Vector Spaces, Eigenvalues, SVD & Multivariable Proofs",
                                        "topics": "Rank-nullity theorem, orthonormal bases, Gram-Schmidt, diagonalization, Taylor theorem in R^n, Stokes & Divergence theorems.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "COL106",
                                "subject_name": "Data Structures and Algorithms",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: ADTs, AVL/2-4 Trees, Tries, Hashing & Graph Theory",
                                        "topics": "Amortized analysis, Skip lists, AVL & (2,4)/Red-Black trees, Suffix tries/KMP, Universal hashing, DFS timestamps, SCCs, Dijkstra & MST proofs.",
                                    },
                                ],
                            },
                        ],
                    },
                    {
                        "semester": 4,
                        "subjects": [
                            {
                                "subject_code": "MTL107",
                                "subject_name": "Numerical Methods and Computations",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Floating Point, Linear Systems, Quadrature & Stiff ODEs/PDEs",
                                        "topics": "IEEE-754 conditioning, LU/Cholesky stability, Newton-Raphson quadratic convergence proof, Splines, Gauss Quadrature, RK4 stability region, Finite differences for Heat/Wave/Laplace PDEs.",
                                    },
                                ],
                            },
                            {
                                "subject_code": "COL331",
                                "subject_name": "Operating Systems",
                                "units": [
                                    {
                                        "unit_code": "Unit-1",
                                        "unit_title": "Unit 1: Kernel Concurrency, Memory Virtualization & Crash Consistency",
                                        "topics": "xv6 scheduling & context switches, lockless/mutex design, multi-level page tables, page fault handling, copy-on-write, journaling file systems.",
                                    },
                                ],
                            },
                        ],
                    },
                ],
            },
        ],
    },
]


def get_college_catalog(
    *,
    university: str | None = None,
    branch: str | None = None,
    semester: int | None = None,
) -> dict[str, Any]:
    """Return hierarchical University -> Branch -> Semester -> Subject -> Unit catalog."""
    universities = COLLEGE_CATALOG
    if university:
        u_q = university.strip().lower()
        universities = [
            u
            for u in universities
            if u["university_code"].lower() == u_q or u_q in u["university_name"].lower()
        ]

    filtered: list[dict[str, Any]] = []
    for univ in universities:
        branches = univ["branches"]
        if branch:
            b_q = branch.strip().lower()
            branches = [
                b
                for b in branches
                if b["branch_code"].lower() == b_q or b_q in b["branch_name"].lower()
            ]
        out_branches: list[dict[str, Any]] = []
        for br in branches:
            sems = br["semesters"]
            if semester is not None:
                sems = [s for s in sems if int(s["semester"]) == int(semester)]
            out_branches.append({**br, "semesters": sems})
        filtered.append({**univ, "branches": out_branches})

    return {"universities": filtered}
