# Exercise 1. The child penalty

A classroom exercise from the Teaching page of Beautiful Danish Data. Students rebuild the event study of Kleven, Landais and Søgaard (2019), "Children and Gender Inequality: Evidence from Denmark", *American Economic Journal: Applied Economics* 11(4): 181–209, on the Danish Register Sandbox.

The sandbox is a made-up population. Nobody in it exists. What you find in it is not evidence about Denmark.

| File | What it is |
|---|---|
| `handout.pdf` | The handout. Read it first |
| `student.do` | The Stata file to complete. It loads the data and leaves four steps to write |
| `solution.do` | **Solution.** The complete Stata file, with the answers to the two extra tasks |
| `solution.R` | **Solution.** The same steps in R; it gives the same numbers |
| `teacher_notes.pdf` | **Holds the answers.** Notes for the teacher: a plan for 90 minutes, common mistakes, what the files show, answers to the discussion questions |

The solutions are public. A teacher who grades the exercise should know that students can find them.

The data are not in this folder. Two downloads of Sandbox 1.1 (100,000 people) are enough: [population](https://github.com/Zhurt0/beautiful-danish-data/releases/download/v1.1.0/datamark-v1.1.0-100k-population-stata.zip) and [income](https://github.com/Zhurt0/beautiful-danish-data/releases/download/v1.1.0/datamark-v1.1.0-100k-income-stata.zip), both for Stata. Unzip them, put all the `.dta` files together in one folder, and set that folder in step 0 of `student.do`.

The check numbers in the handout are for Sandbox 1.1 (version 1.1.0, 100,000 people), in which the paper's child penalty is planted on purpose. Sandbox quick has nothing planted and other people: your numbers will differ there.
