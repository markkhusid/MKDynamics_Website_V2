! Pairwise squared distances for points in the plane.
! For each pair of points (x(i), y(i)) and (x(j), y(j)), store
! (x(i) - x(j))**2 + (y(i) - y(j))**2 in d(i, j).
! This module is original to this site. The f2py build follows the
! workflow in the PRACE course "Fortran for scientific programming".
module distance_mod
    implicit none
    ! Hide every name by default, then publish the one subroutine
    ! Python is meant to call.
    private
    public :: squared_distances

contains

    ! n is an explicit length so f2py can see the shape of every array.
    ! f2py hides n. From Python the call is squared_distances(x, y, d),
    ! and d must already be allocated with shape (n, n) in Fortran order.
    subroutine squared_distances(x, y, d, n)
        implicit none
        ! About 15 significant digits and an exponent range of 1e307.
        ! That is double precision, the same kind NumPy's float64 uses.
        integer, parameter :: DP = selected_real_kind(15, 307)
        ! How many points. Read from the length of x; never written.
        integer, intent(in) :: n
        ! The coordinates. x(i) and y(i) belong to the same point.
        real(kind=DP), intent(in) :: x(n), y(n)
        ! The caller owns this matrix. The subroutine fills it.
        real(kind=DP), intent(inout) :: d(n, n)
        ! i selects the first point (a row). j selects the second (a column).
        integer :: i, j
        ! Differences for the pair being written.
        real(kind=DP) :: dx, dy

        ! The outer loop walks columns. That matches the order Fortran
        ! stores a rank-2 array, so each inner loop uses adjacent elements
        ! of a column of d.
        do j = 1, n
            do i = 1, n
                dx = x(i) - x(j)
                dy = y(i) - y(j)
                ! A point compared with itself lands on the diagonal and
                ! stores zero.
                d(i, j) = dx*dx + dy*dy
            end do
        end do
    end subroutine squared_distances

end module distance_mod
