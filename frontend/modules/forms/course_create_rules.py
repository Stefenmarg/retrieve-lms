field_validation_rules = {
    "Too short (min 3 characterss)": lambda v: len(v) >= 3,
    "Too long (max 255 characterss)": lambda v: len(v) <= 255,
}
