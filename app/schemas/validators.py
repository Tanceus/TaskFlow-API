def reject_nul(value: object) -> object:
    """PostgreSQL text columns and bcrypt cannot store the NUL character."""
    if isinstance(value, str) and "\x00" in value:
        raise ValueError("must not contain NUL characters")
    return value
