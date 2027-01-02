---
title: f2py
---

Calling Fortran from Python with f2py. The matrix example is adapted from Geert Jan Bex, **Fortran for scientific programming** (the PRACE MOOC hosted by FutureLearn), directory `source_code/f2py` of [gjbex/Fortran-MOOC](https://github.com/gjbex/Fortran-MOOC). That course material is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The squared-distance routine and its timing are original to this site.

## What these notebooks do

f2py compiles a Fortran source file and builds a Python extension. After that build, a NumPy array can be passed straight into a Fortran subroutine. The first notebook calls the course routine `norm_matrix_rows`, which divides each row of a matrix by that row's sum. The Fortran listing on that page is the course file, with no added lines. The paragraphs under the listing explain each statement. The second notebook fills a matrix of squared distances. That Fortran file is original, and the comments sit in the source.

Each notebook times three ways of doing the same work. One is an ordinary Python loop. One is the Fortran subroutine called through f2py. One is the NumPy expression for the same arithmetic. NumPy is already compiled code, so its time can sit close to the Fortran time. The wide gap on these pages is between the Fortran subroutine and the Python loop.

## Table of Contents

::::{grid} 1 2 2 2

:::{grid-item-card}
:link: Section_F2PY_Matrices.ipynb

Matrix row normalization
^^^
```{image} images/card_arr_matrix.jpg
:height: 140
:align: center
```

The course routine that makes each row sum to 1, called from NumPy.
:::

:::{grid-item-card}
:link: Section_F2PY_Speed.ipynb

Squared distances
^^^
```{image} images/card_arr_timing.jpg
:height: 140
:align: center
```

The same double loop in Fortran and in Python, on 1000 points.
:::

::::
