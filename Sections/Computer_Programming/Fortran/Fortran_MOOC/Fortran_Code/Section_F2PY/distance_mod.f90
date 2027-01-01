module distance_mod
    implicit none
    private
    public :: squared_distances

contains

    subroutine squared_distances(x, y, d, n)
        implicit none
        integer, parameter :: DP = selected_real_kind(15, 307)
        integer, intent(in) :: n
        real(kind=DP), intent(in) :: x(n), y(n)
        real(kind=DP), intent(inout) :: d(n, n)
        integer :: i, j
        real(kind=DP) :: dx, dy
        do j = 1, n
            do i = 1, n
                dx = x(i) - x(j)
                dy = y(i) - y(j)
                d(i, j) = dx*dx + dy*dy
            end do
        end do
    end subroutine squared_distances

end module distance_mod
