# Website Updates
This file contains a log of updates made to the MKDynamics website. It is used to track changes, additions, and improvements over time.

## 01/01/2027
- Fortran MOOC: a new f2py section. The matrix notebook is adapted from Geert Jan Bex, Fortran for scientific programming (PRACE / FutureLearn), [gjbex/Fortran-MOOC](https://github.com/gjbex/Fortran-MOOC) `source_code/f2py`, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The course module is unchanged, and the notebook explains each of its statements. The Python cells and the original distance routine are commented. On a 2000 by 2000 matrix the Python loop takes 1.894 s, the Fortran subroutine takes 0.02390 s, and NumPy takes 0.00684 s. An original squared-distance routine on 1000 points takes 0.733 s in Python and 0.00386 s in Fortran. NumPy takes 0.01016 s for that case.

## 12/30/2026
- Home, Electronics, and About Me: each page links to [Power-IC Tracker](https://powerictracker.com), a directory and newsletter of newly launched power ICs.

## 12/27/2026
- Finite element analysis: two KiTherm studies of an STPSC10H065B-TR SiC diode on the same 50 mm by 40 mm, two-layer board. One DPAK at 6 A dissipates 10.228 W. The package reaches 208.85 °C and the hand junction estimate is 210 °C, above the 175 °C limit. Four DPAKs sharing 6 A dissipate 1.485 W each. The hottest package reaches 104.54 °C and the hand junction estimate is 105.5 °C. These screens are not a hardware qualification.

## 12/26/2026
- Electronics, Analog/Digital Designs: an LTC4364-2 surge stopper, 12 V pass-through into 4 Ω and a 92 V surge. The board is 70 mm by 50 mm, four layers, 1.6 mm thick. R9 at 92 V is 0.34 W against a 0.125 W derated limit (FAIL). The 4 Ω fault time is 54 ms, so HGATE turns off before the 150 ms pulse ends (FAIL). Q1 P²t has no FDB33N25 SOA number (GAP). KiTherm in still air at 25 °C puts the Q1 package at 43.5 °C and the Q2 package at 35.2 °C on the baseline mesh, and at 43.6 °C and 35.2 °C on the fine mesh. The 12 V junction estimates pass. That screen is not a hardware qualification.
- The same study now draws each copper layer, plays the saved routing steps, and puts the temperature map on the same axes as the layout.

## 12/20/2026
- Finite element analysis: a KiTherm study of a Vishay 20TQ045S Schottky diode on a 50 mm by 40 mm, two-layer board. The diode dissipates 1.4 W in still air at 25 °C. The package reaches 48.25 °C on the baseline mesh and 48.29 °C on the fine mesh. KiTherm models the package, not the die. A hand estimate of the junction, from the tab temperature and the datasheet junction-to-case resistance, is 49.38 °C.

## 12/16/2026
- Master of Science in Engineering: EEE572 Advanced Power Electronics joins the section. The study is an isolated forward converter, about 100 V to 12 V at up to 20 A. It compares diode rectification with synchronous rectification, then covers magnetics, device stress, loss, the output capacitor, the optoisolator, PLECS simulations, average and small-signal models, current sharing, datasheet values, LT8311 timing, and a k-factor Type II controller.

## 12/13/2026
- Electronics, Analog/Digital Designs: the OPA365 Figure 8-5 page now opens on two cards. The LTspice card describes the multiple-feedback filter on sheet `Figure_8_5_MFB_500kHz_ac.asc` and links the eight analyses. The KiCad card describes the schematic, the 42 mm by 28 mm layout, and the 3D view. The Analog/Digital card uses the LTspice drawing.

## 12/05/2026
- Electronics: twelve BetterSPICE example circuits now play in the browser viewer. The 12 V to 5 V buck sits with the other power supplies. The other eleven are under Live circuits. Each frame loads `https://bspicesim.com/view/` with the example file. The site does not host the simulator.

## 11/27/2026
- Finite element analysis: a notebook integrates transient heat conduction for one 2512 chip on an FR4 coupon at 0.1 W. The chip is the KiCad solid `R_2512_6332Metric.step`. Each trace is 20 mil wide and 1 inch long. The run covers 585 s. On this coupon the hottest node reaches 56.53 °C, and the page includes a movie of that rise.

## 11/26/2026
- Finite element analysis: a new page solves static current conduction and Joule heating in a one-net copper trace. KiCad 9 exports the copper, Salome 9.16 meshes it, and ElmerSolver 26.2 drives 0.5 A through the trace from a 12 V pad. The board dielectric and the air are not in the model. The potential drop on this short path is 3.35 mV.
- Fortran: fplotlib is now a section under Fortran. Two LFortran notebooks sit under that page. The demo notebook shows a damped sine, the sine and cosine together, and the same pair as subplots. The animation notebook shows a rotating Möbius strip. The section cards use those figures.
- Fortran: the fplotlib section now includes the travelling-wave notebook. It draws the damped wave from the fplotlib gallery and saves a 40-frame GIF. The section card uses that animation.

## 11/22/2026
- Fortran DFFT: the 1 Hz square-wave introduction now says 1 Hz. The documented run passes the sample rate and the number of periods, and the frequency column starts at 0 Hz. The tutorial example is a real-to-complex FFTW3 program. The compile lines include `-I/usr/include`.
- Power electronics: the 120 V to 12 V buck feedback divider is 14 kohm over 10 kohm, which divides 12 V down to 5 V.

## 11/14/2026
- Resume: the ASU engineering coursework now lists Computer Controlled Systems and Python for Rapid Engineering Solutions.

## 11/13/2026
- Applied Data Science Capstone: a new top-level section, placed above Website Updates, publishes the Falcon 9 landing study from [Applied_Data_Science_Capstone](https://github.com/markkhusid/Applied_Data_Science_Capstone). The lab notebooks are off this site. The week pages carry the results: the 90-flight table, the SQL queries, the six exploratory plots, the CCAFS SLC-40 distances, the Dash screenshots, and the four classifiers. On the saved test split, logistic regression, the support vector machine, and k-nearest neighbors each score 0.833. The decision tree's cross-validation score is 0.875 and its test accuracy is 0.667. The December 2022 slide deck stays in that repository. The counts on the week 1 page come from `dataset_part_2.csv`, because the notebook filed as the wrangling lab in the repository is a second copy of the web-scraping lab.
- Applied Data Science Capstone: the week pages now include original SQL and Python for those published results. The IBM notebooks stay off the site.
- Applied Data Science Capstone: the week cards now each show a figure. Week 1 uses the orbit-rate chart, week 4 uses the test-accuracy chart, and week 5 uses the title slide with the Skills Network logo cropped off.

## 11/01/2026
- Control Systems: the root-locus and dual-tank notebooks from John D. Hedengren's [Process Dynamics and Control](https://apmonitor.com/pdc) course join the section. They are [`Root_Locus_Plot.ipynb`](https://github.com/APMonitor/pdc/blob/master/Root_Locus_Plot.ipynb) and [`Dual_Tank_Level.ipynb`](https://github.com/APMonitor/pdc/blob/master/Dual_Tank_Level.ipynb). The lessons are [Stability Analysis](https://apmonitor.com/pdc/index.php/Main/StabilityAnalysis) and [Liquid Level Control](https://apmonitor.com/pdc/index.php/Main/LevelControl). The cells were run in the jlab environment with SymPy 1.14.0 and SciPy 1.17.1.
- Control Systems: the SciPy and GEKKO differential-equation notebooks from John D. Hedengren's [Process Dynamics and Control](https://apmonitor.com/pdc) course join the section. They are [`Solve_ODEs_with_scipy.ipynb`](https://github.com/APMonitor/pdc/blob/master/Solve_ODEs_with_scipy.ipynb) and [`Solve_ODEs_with_gekko.ipynb`](https://github.com/APMonitor/pdc/blob/master/Solve_ODEs_with_gekko.ipynb). The cells were run in the jlab environment with SciPy 1.17.1 and GEKKO 1.3.3.
- Control Systems: a new top-level section starts with the Laplace-transform notebook from John D. Hedengren's [Process Dynamics and Control](https://apmonitor.com/pdc) course. The notebook is [`Sympy_Laplace.ipynb`](https://github.com/APMonitor/pdc/blob/master/Sympy_Laplace.ipynb) in the [APMonitor/pdc](https://github.com/APMonitor/pdc) repository. The cells were run in the jlab environment with SymPy 1.14.0 and GEKKO 1.3.3.

## 10/31/2026
- Fortran: the Neural Fortran section adds the programs from the `example/` directory of [neural-fortran](https://github.com/modern-fortran/neural-fortran). Each page shows the unchanged source, an fpm package file, the fpm 0.10.1 release build, and the saved run. The existing sine-wave page stays the CSV tutorial. On this machine the dense MNIST network reached 97.000% validation accuracy after 10 epochs. The locally connected network reached 90.71% validation accuracy and 90.49% test accuracy after 20 epochs. The convolutional network reached 90.94% validation accuracy at epoch 16, then the last epoch printed 9.83% and the test accuracy was 9.82%.
- Fortran: each object-oriented Fortran page credits Jonas Lindemann and links to his [oop_fortran](https://github.com/jonaslindemann/oop_fortran) repository.
- Fortran: the object-oriented Fortran pages show each procedure as highlighted source, then explain it. Calculations sit next to the Fortran or C++ that implements them. The pages keep the configure, compile, and run output from this machine, and the particle page plays a short recording of the Qt window. The lecture PDF stays in Jonas Lindemann's repository.
- Fortran: object-oriented Fortran examples from Jonas Lindemann's [oop_fortran](https://github.com/jonaslindemann/oop_fortran) repository join the Fortran section. The pages cover the shape classes, a Fortran main that calls C++, a Qt particle viewer, and a 2D bar stiffness matrix. The lecture PDF stays in that repository.

## 10/27/2026
- Raspberry Pi: the Exploring Raspberry Pi page now includes the programs from the [Raspberry-Pi](https://github.com/markkhusid/Raspberry-Pi) repository. The page shows each C, C++, Cython, and Chapter 6 source once, the saved ARM sizeof output, the GPIO notebook, and the cyclictest summary from `histogram.dat`. The object files, binaries, and the rt-tests submodule pin remain in the repository.

## 10/17/2026
- Electronics, Analog/Digital Designs: the OPA365 Figure 8-5 multiple-feedback 500 kHz low-pass filter joins the section. Eight notebooks cover the closed form, ngspice, LTspice, a 32-corner transient check, Monte Carlo, temperature, sensitivity, and derating. The datasheet PDF and the TI macromodel stay off the site.
- Electronics, Analog/Digital Designs: the OPA365 Figure 8-6 notebooks add a 10 kHz passband transient, the DC sensitivity of the output voltage, and bar charts of applied voltage and power against the rating and the derating limit. The datasheet PDF and the TI macromodel stay off the site.

## 10/16/2026
- C++ programming: the Object-Oriented Programming Using C++ lessons link the book title to its Amazon page.
- C++ programming: the C++ samples on the Learn Modern C++ and Object-Oriented Programming Using C++ pages are syntax-highlighted. The Object-Oriented Programming Using C++ lessons no longer show the jupytext header.

## 10/12/2026
- C++ programming: the Learn Modern C++ pages no longer show the jupytext header.
- Ham radio: the 4NEC2 dipole is retuned as an inverted V with the apex at 10 m. At 14.300 MHz the feed is 50 ohm and the 50 ohm SWR is 1.00.
- Ham radio: the 4NEC2 page replaces the under-construction note. It follows a 14.300 MHz dipole run in 4NEC2 5.8.16, with the symbols window, the feed-point result, and the three pattern views.
- Ham radio: a Broadband Hamnet page joins the projects section. Two WRT54GL routers on firmware 3.1.0 link two laptops, and the page plays the mesh-status and HTTP clip.

## 10/11/2026
- Ada disassembly: AMD64, ARM64, ARM32, and i386 pages now show objdump output, with the address, the machine bytes, the instruction, and a comment, interleaved with the Ada source. Where the two integers are constants, the compiler stores the sum 8. Where the program reads the integers, the listing shows the add and Ada's overflow check. The i386 object has no line-number table, so its three assignment lines were placed by hand.
- C++ and Pascal disassembly: the built programs from the Disassembling-Binaries tree now have objdump pages. C++ `add.cpp` is on AMD64, ARM64, ARM32, and i386, and each object adds the two ints. Pascal pages cover the AMD64 integer add, real add, function call, and writeln, the ARM64 integer add, multiply, real add, and function call, and the ARM32 integer add. On these Free Pascal builds INTEGER is a 16-bit Smallint. The i386 Pascal directory saves sources, and the writeln object there is a 64-bit ELF whose code matches the AMD64 writeln page.
- Fortran i386 disassembly: the built programs from the Disassembling-Binaries i386 tree now have objdump pages. Integer add, multiply, and divide, real add, and the if-then are listed with the address, the machine bytes, the instruction, and a comment. Default integer and real are four bytes. The real add uses the x87 unit. The if-then reads an integer and prints when it is greater than 5.
- Finite element analysis: the CAELinux page replaces the under-construction note. It follows a Salome-Meca 2015.2 session from the sketch and the extrusion through the mesh, ElmerGUI, and a displacement plot.
- Power electronics: the 120 V to 12 V buck and the 50 V to 12 V buck join the power-supplies section. The 120 V page includes the passives notebook, and the 50 V page includes the inductor-core sheet. The 100 V forward converter page adds the bench photos of the TL494 timing ramp.
- Finite element analysis: the OpenFOAM propulsor page links the tutorial-propeller repository, plays the 10 s mid-plane movie, and shows the efficiency, thrust, and torque plots. The mean open-water efficiency on that coarse run is 0.564 and is marked illustrative.
- Useful links: bookmarks from the personal bookmark file are grouped on the useful links page. Each listed link answered when it was checked. Dead links, sign-in screens, personal files, and redirects onto unrelated sites were left out.

## 10/10/2026
- Fortran AMD64 disassembly: each operation's listing is now objdump output, with the address, the machine bytes, the instruction, and a comment, interleaved with the Fortran source.
- Fortran AMD64 disassembly: division, real add, real multiply, if-then, a function call, and print join the integer add and multiply pages. Each listing is from a current gfortran build of the program in the Disassembling-Binaries AMD64 tree.
- Fortran AMD64 disassembly: a multiplication page joins the addition page. The product is one `imul` of the two integers. The placeholder HTML is not the page.
- Fortran AMD64 disassembly: the addition page replaces the under-construction note. The writeup follows the captured Intel-syntax session. The ARM listing that had been pasted into the old HTML is not on the page.
- CSE543 Fuzzer Project: a separate page walks through the submitted C program. Fuzz Them All stays the short mutator note. The handout, the seed file, and the notebook's notes on the target stay off the site.
- CSE543 TCP and UDP spoofing: each page now shows a deweaponized packet builder. The send is a logger. The sequence-number search, the lab host, and the original notebooks stay off the site.
- CSE543: the Caesar page links the Grokipedia article on the Caesar cipher. The Esper page links the Grokipedia articles on the circular shift and the XOR cipher.
- CSE543 Pwn Them All: each step now covers the method, what was new, the lesson, and the mitigation. Request traces, passwords, and flags stay off the site.

## 10/9/2026
- Master's in Computer Science: CSE543 Information Assurance and Security, with rewritten pages for the two ciphers, crash finding, the web lab, TCP and UDP spoofing, and a small fuzzer. Assignment directions, identifiers, lab targets, and working exploits stay off the site.
- CSE543: the lab pages are markdown. The crash page shows the C and why a short input faulted. Inputs that redirect execution stay off the site.

## 10/4/2026
- Fortran array timing: the writeup now says the comparison uses 10,000 by 10,000 arrays.
- EEE571 PSCAD: the uncompensated load-end peak is about 770 kV in both the Part 3 reading and the pre-insertion comparison.
- Python Playground: remove the jupytext header that was showing as text at the top of the pages.
- Python Playground: the landing page shows image cards for the four chapters.
- Fortran DFFT switched sine: the parameter comments now match the 100 kHz sample rate, the 1 kHz sine, and the 500 Hz gate.
- Search engines: sitemap.xml and robots.txt list pages at https://www.mkdynamics.net.

## 10/3/2026
- Electronics: the Solar Power Projects page now links to the Amazon page for Take Back the Power!
- Fortran: an LFortran section recomputes the five discrete Fourier transform examples.
- Fortran: the LFortran pages name the LFortran kernel, explain each code cell, and show the command that draws the spectra.
- Fortran: the LFortran notebooks include `plot_spectrum.py`, a phase plot, and a closing reading of the magnitude and phase figures.

## 10/1/2026
- Master's in Computer Science: CSE548 Advanced Network Security, with notebooks for the packet-filter firewall and the SDN firewall.
- CSE571 Project 1 data analysis: the trajectory movie is the saved MP4 published with the site, with a play button, so the live site can play it.
- CSE572 Data Mining Project 2: removed the local random glucose-matrix notebook from the project page.

## 9/30/2026
- Master's in Computer Science: CSE572 Data Mining course page with written summaries of the three projects (time in range, meal classifier, cluster validation). Assignment handouts and the glucose and insulin logs stay off the site.
- CSE572 Data Mining: each project page links to its notebooks (Project 1 submission, Project 2 training, test, and test-matrix generator, Project 3 clustering and the training notebook stored with that project).
- CSE572 Data Mining: the course navigation lists the three projects. Notebook pages are titled by project number and name, and the notebooks include headings and short explanations of the code.

## 9/26/2026
- LT3010 decks and logs are named P5V.
- Analog/Digital notebook plots are stored in the notebooks so they render on GitHub. LT3010-5 worst-case and Monte Carlo now include an LTspice run next to the analytical and ngspice results. Pages added with Grok Build are marked "Created with Grok Build" under the title.

## 9/25/2026
- Electronics, Analog/Digital Designs: OPA365 datasheet Figure 8-6 three-pole Sallen–Key low-pass filter. Eight notebooks (analytical transfer function, ngspice, LTspice, worst case, Monte Carlo, temperature, sensitivity, derating) plus the `opamp_design` package. Clean rebuild HTML.
- Electronics, Analog/Digital Designs: LT3010-5 datasheet example (5 V at 50 mA, 1 µF capacitors, VIN 5.4 V to 80 V). Ten notebooks rerun with ngspice, plus the `p5v_design` package. Clean rebuild HTML.

## 7/26/2026
- Beej Guide C: complete chapters 5–7 (pointers, arrays, strings) with executable notebooks, technical card images, TOC rebuild; clean rebuild HTML.
- Fortran MOOC: convert remaining section heads with site-wide `{tableofcontents}` (or empty heads) to card TOCs with images; clean rebuild HTML.

## 7/25/2026
- Deploy fix: commit Floating Point head HTML/JSON under _build (page was source-only and missing on live site).
- Fortran MOOC Bit Manipulations: MD head with card TOC and Unsplash images; clean rebuild HTML.
- Fix Ball Throw card image: commit built trajectory asset (was missing under /build due to gitignore).
- Fortran MOOC Ball Throw: convert head to MD with single card TOC and parabolic trajectory image; clean rebuild HTML.
- Fortran MOOC Arrays: new card images for Linear Transform and Submatrices; clean rebuild HTML.
- Fortran MOOC Arrays section: card TOC with Unsplash images for all array subsections; clean rebuild HTML.
- Fortran section: remove legacy jupytext raw cells; fix Floating Point page headings and card TOC; new floating-point card image; clean rebuild HTML.
- Fortran MOOC landing page: topic card grid with free Unsplash images + attribution; clean rebuild HTML.
- Added many Fortran MOOC notebooks from remaining OG course sources (hello, GCD, leap year, types, strings, random, primes, Fibonacci, Kaprekar, coins, Hanoi, etc.) with FPM packages and step-by-step explanations; clean rebuild HTML.
- Restored card thumbs to `{image}` (cards are links again); lightbox only for content `{figure}` images; clean rebuild HTML.
- Made content figures clickable to expand (lightbox); card images stay non-expanding links; clean rebuild HTML.
- Projects polish: enable debug, uncomment valuable prints, annotated plots with in-frame labels, descriptive text; website-scale midterm/final demo data; **Grok Build** now used for site authoring; clean rebuild HTML.
- Fixed doubled page titles (MyST frontmatter title instead of body H1); Project 1 prints/plots executed with outputs; clean rebuild HTML.
- HW Modules 10–11 debug enabled with annotated plots; single top-level headers cleaned in added EEE591 content; project cards with Unsplash images + credits; rebuild HTML.
- Distinct Module 2 integral card images; HW3 with DEBUG on, executed outputs, and explanations; HW4 classical demodulator walkthrough with debug prints, annotated plots, and BER; rebuild HTML.
- Added EEE591 Python for Rapid Engineering Solutions (homework modules with executable notebooks, projects), more SLAE64 Module 1 sections, LiveOverflow, shellcode x86, and DFFT 50 Hz sine content; cleaned junk files and rebuilt the site.

## 1/3/2026
- Added EE571 AI Project 1.

## 1/1/2026
- Happy New Year!  Started to add more MCS projects.

## 12/31/2025
- Finished the addition of the MCS Portfolio Project.  Added EEE571 Project.

## 12/29/2025
- Finished CSE548 portion of MCS Portfolio Project.  Starting on CSE572 portion.

## 12/26/2025
- Added more content to MCS portfolio.  Numerous fixes throughout entire website.

## 12/25/2025
- Merry Christmas!

## 12/24/2025 
- Continuing process of removing legacy Myst directives and correcting Tables of Contents.

## 12/20/2025
- Added my MCS Portfolio Project.  Numerous fixes to many pages.  Still much to do.

## 12/19/2025
- Converting the entire website into the Jupyter Book 2 platform.  This involves converting all legacy content into Myst-NB markdown format.  This is a significant undertaking, but it will allow for a more modern and interactive website.

## 7/21/2025
- Added new section on Disassembling Binaries for Fortran ARM64, including `div_int` example.  Starting to work on 'sub_int'.

## 12/26/2024
- Continuing to import SLAE64 from legacy HTML.  Added GDB Test and Hello World sections.  Added Amazon affiliate links.  Rebuilt book to clean up dangling links.

## 12/25/2024
- Merry Christmas! Cleaned up misc section.  Numerous fixes to site structure and content.  Added Amazon affiliate link to Fortran section.  Brought over useful links section from old website.

## 12/24/2024
- Merry Christmas Eve! Changed over AWS webserver to point to Version 2 of the website.  The new website is now live!  It is built using the Jupyter Book format.  I have allot of work to do to port all of the old html content into Myst-NB markdown format.  ChatGPT makes this much easier!  I will be working on this over the next few weeks.  Code for the old website is still available on my Github repository.

## 12/22/2024
- Working on converting entire website to Jupyter Book format (i.e. version 2).

## 6/1/2024
- Updated resume. Work continuing on version 2 of this website.

## 12/27/2023
- Updated C++, Fortran and Python sections.

## 1/1/2023
- Happy New Year!

## 12/25/2022
- Major additions / updates to Fortran and C++ sections.

## 11/2/2022
- Added section for C++.

## 8/14/2022
- Updated About Me Section with new resume, Coursera and Kaggle certificates.

## 7/31/2022
- Updated About Me Section with new Coursera and Kaggle certificates.

## 5/1/2022
- Added Section 2 to Guide to Fortran 2008 Programming. Updated resume with new Coursera certificate.

## 4/27/2022
- Updated resume in About Me page.

## 4/15/2022
- Started converting Introduction to Programming Using Fortran into Jupyter Book.

## 4/10/2022
- Converted Modern Fortran section into Jupyter Book format. Other Fortran sections to follow.

## 4/08/2022
- Updated resume in About Me Section.

## 4/4/2022
- Happy birthday to me!

## 2/20/2022
- Started to convert Misc section to Jupyter Book.

## 2/5/2022
- Added Kaggle and Tryhackme certificates to About Me section.

## 10/31/2021
- Added Coursera certificates to About Me section.

## 10/20/2021
- Updated About Me section.

## 10/16/2021
- Added Listing 4_8 into Modern Fortran Section.

## 10/3/2021
- Added additional entries into Modern Fortran Section.

## 9/6/2021
- Added Modern Fortran Section.

## 1/23/2021
- Rewrote Computer Security GDBTest section in Jupyter Notebook format.

## 7/12/2020
- Continuing to convert Guide to Fortran 2008 Programming Section into Jupyter Notebooks.

## 5/16/2020
- Started to convert Guide to Fortran 2008 Programming Section into Jupyter Notebooks.

## 3/8/2020
- Fixed Guide to Fortran 2008 Programming Section.

## 2/1/2020
- Added add_int.c on AMD64 platform to Disassembling Binaries section.

## 1/1/2020
- Happy New Year!

## 5/19/2019
- Continue work on GDB Test in SLAE64.

## 5/13/2019
- Started on GDB Test in SLAE64.

## 5/5/2019
- Finished Reducing Instruction Sizes and Removing Nulls in SLAE64.
- Started on Data Types in SLAE64.

## 4/24/2019
- Continuing on Reducing Instruction Sizes and Removing Nulls in SLAE64.

## 4/20/2019
- Started on Reducing Instruction Sizes and Removing Nulls in SLAE64.

## 4/14/2019
- Completed updates to SLAE64 -> Hello World in 64 Bit Assembly.

## 4/7/2019
- Updates to Computer Security -> Disassembling Binaries -> Fortran ARM 32-Bit.
- Updates to Computer Security -> SLAE64 -> Hello World in 64 Bit Assembly.

## 4/6/2019
- More updates to Computer Security -> SLAE64 -> Hello World in 64 Bit Assembly.

## 4/4/2019
- Happy birthday to me!

## 3/31/19
- Started updating screenshots in Computer Security -> SLAE64 -> Hello World in 64 Bit Assembly. Added more verbage as well.

## 3/30/19
- Made updates to Computer Security -> SLAE64 -> Hello World in 64 Bit Assembly. Also cleaned up file structure some more.

## 3/27/19
- We are back! Started updating file structure for Computer Security -> SLAE64.

## 1/26/2019
- Added content to Computer Security -> Disassembling Binaries -> Fortran -> ARM32.

## 1/23/2019
- Added Computer Security -> Disassembling Binaries -> C -> Splash screens.

## 1/21/2019
- Added Computer Security -> Disassembling Binaries -> Ada -> ARM64 Section.

## 1/20/2019
- Added Ada Section to Computer Security -> Disassembling Binaries.

## 1/14/2019
- Added content to Disassembling Fortran Executables for 64-bit ARM Platform.
- Continued work on Protostar Stack0 i386.

## 1/13/2019
- Added Disassembling Fortran, C, C++, and Pascal Binaries Placeholders to Computer Security Section.

## 1/5/2019
- Added Disassembling Binaries to Computer Security Section.

## 1/4/2019
- Added ARM section to Protostar Exploit Exercises Stack0.

## 1/2/2019
- Added layout and routing for Quasi-DC Power Converter to Electronics Section.

## 1/1/2019
- Happy New Year!

## 12/30/2018
- Added Quasi-DC Power Converter to Electronics Section.

## 12/28/2018
- Updates to SLAE64 section. Added The Stack and Arithmetic Operations in 64 Bit section.

## 12/22/2018
- Updates to SLAE64 section. Added Moving Data in 64 bit environment section.

## 12/16/2018
- Updates to SLAE64 section. Added GDB+GEF and Radare2 Disassembly.

## 12/9/2018
- Updates to LiveOverflow bin0x0C section. This section goes into great detail on Protostar's stack0 exercise.

## 12/2/2018
- Added assembly program hello world for 64 Bit x86_64 platform under SLAE64 section.
- Added simple shellcode for ARM platform a Raspberry Pi 2.
- Added section on Simulating ARM platform in QEMU under Single Board Computers Running Linux.

## 11/24/2018
- Added unique website hit counter with hashed client IP in SQLite database to prevent client tracking by server.

## 11/17/2018
- Added new section under Ham Radio titled Broadband Hamnet. In this section I demonstrate a two-node Broadband Hamnet.

## 11/15/2018
- Added new section under Computer Security titled SLAE64. This section follows the Pentester Academy SLAE64 Assembly Language and shellcoding on Linux course.

## 11/14/2018
- Added new section under Computer Security titled LiveOverflow. This section follows the videos from the Youtuber by that name.

## 11/11/2018
- Added PHP web hit counter.
- Added PHP to site that included numerous backend updates.

## 10/30/2108
- Attended presentation by Jayson Street at my Alma Mater. Added my notes under Computer Security.

## 10/27/2018
- Updates to Basic Linux Exploits in Computer Security Section.

## 10/24/2018
- Updated list of Useful Links in HAM Radio section.

## 10/14/2018
- Updates to Basic Linux Exploits in Computer Security Section.

## 10/5/2018
- Updated resume in About Me section.
- Corrected formatting.

## 10/2/2018
- Added subsection on shellcode development to Computer Security.
- Duplicated entire website onto AWS cloud at www.mkdynamics.net.

## 8/6/2018
- Rearranged Projects on Home Page by order of increased activity.
- Started to use Jupyter Notebook for applicable Python scripts.

## 7/14/2018
- Added Conway's Game of Life to Python section. Fixed the script to correct file I/O error.

## 7/8/2018
- Added Python section. Updated SBC and Fortran sections.

## 1/22/2018
- Added the first ten pages of my notes for the Security Tube's Buffer Overflow Megaprimer course.

## 1/7/2018
- Updated Computer Security Section with The Security Tube material.

## 1/1/2018
- HAPPY NEW YEAR! Lots of fun and exciting things planned.

## 6/27/2017
- Added section linking to DIY Grid.

## 2/23/2017
- Updated Ham Radio section to include separate section for packet radio.

## 1/28/2017
- Added video of successful pings and replies over AX.25 between two VHF radios.

## 1/23/2017
- Added video of Raspberry Pi sending out ping packets over AX.25 over VHF radio.

## 1/15/2017
- Added photos of initial assembly and test of 100V to 5V 10A Forward Converter.

## 1/11/2017
- Added photos of PCB of 100V to 5V 10A Forward Converter.

## 1/1/2017
- Happy New Year! Go Trump!

## 10/6/2016
- Added section on hacking the TL494 LTSpice model.

## 8/21/2016
- Started a multithread debug stepthrough of OpenMPI Fortran program.

## 8/7/2016
- Added a "Howto" on compiling, linking and running an OpenMPI Fortran program.

## 8/4/2016
- Added information on lessons learned for making OpenMPI work with the Eclipse IDE + Photran + Parallel Tools Platform.

## 7/25/2016
- Updated Raspberry Pi Supercomputer section to include Parallel Fortran code.

## 7/4/2016
- Added content for the CAELinux link.
- Added Salome-Meca + Code Aster modeling section for RPi3 Supercomputer section.

## 6/8/2016
- Added Raspberry Pi 3 Supercomputer section.
- Added thermal impedance calculations for Raspberry Pi 3.

## 2/1/2016
- Updated Fortran section with additional code.

## 1/29/2016
- Added design calculations for DCDC converters to website.

## 12/9/2015
- Installed Apache webserver onto CubieTruck single board computer.
- Moved website onto CubieTruck.
- Updated CubieTruck section of website.

## 11/27/2015
- Designed Trifecta Upload Box block diagram.
- Designed TRIAC clamping circuit for Trifecta Upload Box.
- Installed CAELinux into Virtual Machine.
- Performed thermal analysis with CAELinux Salome-Aster-Paravis toolset.

## 11/25/2015
- Happy Thanksgiving!

## 11/18/2015
- Had a successful two-sided, powered test of the dual-diode box.
- Worked out myriad grounding issues when interfacing disparate power systems.

## 11/17/2015
- Continued two-sided testing of dual-diode box.
- Revised and extended claims for patent application.

## 11/11/2015
- Updated dual diode box section with videos.

## 11/10/2015
- Added assembly language programming section.
- Added assembly language programs for i386 and C64.

## 9/14/2015
- Added section for Trip to Yugeshima.
- Added photos from Trip to Yugeshima.

## 4/6/2015
- Added 50V to 12V 5A Synchronous Buck Converter Files to website.
- Changed architecture of Current Project to reflect suggestions from applications engineer.

## 4/5/2015
- Happy Passover and Easter!
- Updates to Electronic Circuits pages.

## 4/4/2015
- Happy birthday to me!
- First draft of isolated synchronous forward SMPS architecture completed and sent out for comments and review.
