"""OA Gap and iteration metrics."""


def compute_oag(integer_obj: float, relaxed_obj: float) -> float:
    """Compute the OA Gap (%) per equation (83).

    OAG = 100 * |integer_obj - relaxed_obj| / |integer_obj|

    Returns 0.0 if integer_obj is zero to avoid division by zero.
    """
    if abs(integer_obj) < 1e-15:
        return 0.0
    return 100.0 * abs(integer_obj - relaxed_obj) / abs(integer_obj)
