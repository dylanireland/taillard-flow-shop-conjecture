# How many machines does Taillard's flow shop conjecture allow?

By Dylan Ireland, December 2026. Not peer reviewed. Corrections are welcome: please open an issue.

In 1993 E. Taillard published test problems for the planning of production lines that are still in use [1]. The
paper contains a conjecture: if the number of machines is fixed and there are many jobs, then the best schedule is
almost always exactly as short as a simple lower bound. F. P. Coutinho announced a proof in November 2026 [3]. An
earlier report by Taillard asks only that there are many more jobs than machines. The paper in this repository,
[paper.tex](paper.tex), works out how many machines are allowed.

The paper is on Hexagon: [hexagon:2612.10490](https://hexagonmath.org/2612.10490).

## The problem

Each of n jobs has to pass m machines: first machine 1, then machine 2, and so on. A machine works on one job at a
time, and all machines take the jobs in the same order. Which order gets the work done first?

Here is an example with three machines and four jobs. The numbers are the times that the jobs need.

| | A | B | C | D |
| --- | --- | --- | --- | --- |
| machine 1 | 1 | 2 | 4 | 3 |
| machine 2 | 5 | 6 | 4 | 5 |
| machine 3 | 3 | 4 | 2 | 1 |

Machine 2 has the most work, 20 units of time. It cannot start before the time 1, because every job needs at least
1 unit on machine 1. After its last job, that job still needs at least 1 unit on machine 3. So no schedule is
shorter than 1 + 20 + 1 = 22, and the order A, B, C, D takes exactly 22.

This calculation can be made for every machine. The largest of the results is the lower bound.

## The question and the answer

Let all times be random whole numbers from 1 to 99. How often is the best schedule exactly as long as the lower
bound? The answer for a large number n of jobs depends on the number m of machines compared with

    L = ln(n) / ln(99)

which is a small number: 1.4 for 500 jobs and 4.5 for a billion jobs. When n grows without limit, the chance tends

- to 100 percent for up to L machines,
- to 2L/m - 1 for m between L and 2L machines,
- to 0 for more than 2L machines. (The proof needs that m stays below a power of n with an exponent smaller than 1/2.)

So it is not enough that there are many more jobs than machines, and Taillard was right to fix the number of
machines. For a fixed number of machines, and for a little less than L machines, this was known before, see below.

## The idea

If the lower bound is reached, then the machine with the most work never waits. The first job gets there as early
as possible. The second job has to arrive before the first one is finished, and it cannot pass the first job on the
way. If there are few machines on the way, then there are jobs that rush through in the shortest possible time. If
there are many, then there are none, and the second job gets stuck behind the first one, like a car behind a truck.

This also gives a quick test for a single problem: if no job can follow the first one in time, then the lower bound
cannot be reached.

## What it says about problems of the usual size

The statement above is about the limit, and the usual test problems are far away from it. But the quick test works
for every problem. It shows for 91 of Taillard's 120 test problems that the best schedule is longer than the lower
bound. For random problems, this is the share that the test leaves open:

| | 5 machines | 10 machines | 20 machines | 50 machines |
| --- | --- | --- | --- | --- |
| 10 jobs per machine | 68 % | 39 % | 16 % | 3 % |
| 100 jobs per machine | 84 % | 54 % | 22 % | 3 % |

## Check it

    python3 verify.py

This needs Python 3.8 or later and no other packages, and it takes two to three minutes. The last line has to be
CONFIRMED. The program makes the 120 test problems from their starting numbers, finds the lower bounds that Taillard
printed in 1989, and applies the quick test. It also checks two lemmas of the paper on small problems, where it can
try all orders of the jobs, and it makes the tables of the paper.

    python3 second_check.py

This takes about a minute. It shares no code with the first program and finds the same numbers in other
ways. For random problems with 2 machines and 400,000 jobs it builds a schedule that reaches the lower bound. Both
programs run on GitHub after every change. The file [data.json](data.json) has the data of the test problems.

The programs only look at examples. The statement about the limit rests on the proof, which does not use them.

## Earlier work

- The conjecture and the test problems are by Taillard [1], and so is the version for a fixed number of machines [2].
- F. P. Coutinho has a proof for a fixed number of machines [3]. An inequality in another preprint of the same author
  [4] also covers a growing number of machines up to a little less than L. The paper here has its own proof of this
  part. The statements for L and more machines are new, as far as we know.
- For a fixed number of machines, R. A. Koryakin (2005) and R. A. Koryakin and S. V. Sevastyanov (2006) compared schedules for
  random problems with the load of the busiest machine. These are the oldest probabilistic results for m machines that we
  found. They are weaker than equality.
- J. A. Alejandro-Soto, C. Segura and J. A. Trejo-Sánchez [5] have stronger lower bounds. The quick test is a fast and
  weaker form of one of them.
- M. J. Streeter and S. F. Smith [6] proved the similar conjecture for the job shop with a fixed number of machines.
  Whether it is true for a growing number of machines is an open question.
- The proof for few machines uses the Steinitz lemma, with the constant of V. S. Grinberg and S. V. Sevast'yanov.

How the work was made is stated in the Acknowledgments of the paper.

1. E. Taillard, [Benchmarks for basic scheduling problems](https://doi.org/10.1016/0377-2217(93)90182-M), *European
   Journal of Operational Research* 64 (1993), 278-285. Free version: [report of
   1989](https://mistic.iict-heig-vd.ch/taillard/articles.dir/Taillard1993EJOR.pdf).
2. E. D. Taillard, [Recherches itératives dirigées
   parallèles](https://mistic.iict-heig-vd.ch/taillard/articles.dir/Taillard1993PhD.pdf), thesis no. 1153, École
   Polytechnique Fédérale de Lausanne, 1993.
3. F. P. Coutinho, [A proof of Taillard's flow-shop conjecture: the machine lower bound is exact with high probability
   for a fixed number of machines](https://doi.org/10.2139/ssrn.7688940), preprint, November 2026.
4. F. P. Coutinho, [When does a lower bound solve the distributed assembly
   flowshop?](https://doi.org/10.21203/rs.3.rs-11639999/v1), preprint, November 2026.
5. J. A. Alejandro-Soto, C. Segura and J. A. Trejo-Sánchez, [Bounds for the permutation flowshop scheduling
   problem](https://arxiv.org/abs/2509.23512), *Computers & Operations Research* 191 (2026), 107445.
6. M. J. Streeter and S. F. Smith, [How the landscape of random job shop scheduling instances depends on the ratio of
   jobs to machines](https://arxiv.org/abs/1110.0024), *Journal of Artificial Intelligence Research* 26 (2006),
   247-287.

The paper has the full list of references.

## License and citation

Programs: MIT License. Paper and text: CC BY 4.0. See [LICENSE](LICENSE) and
[LICENSE-TEXT.md](LICENSE-TEXT.md). To cite this work, use [CITATION.cff](CITATION.cff) or the "Cite this
repository" button on GitHub.
