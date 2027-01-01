---
title: f2py
---

Calling Fortran from Python with f2py. The matrix example is adapted from Geert Jan Bex, **Fortran for scientific programming** (the PRACE MOOC hosted by FutureLearn), directory `source_code/f2py` of [gjbex/Fortran-MOOC](https://github.com/gjbex/Fortran-MOOC). That course material is [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The squared-distance routine and its timing are original to this site.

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
