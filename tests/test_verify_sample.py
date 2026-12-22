from studies.thesis_half_life.verify_sample import find_line, shapes, to_lines


def test_shapes_cover_dollars_thousands_and_millions():
    assert {"1,234.5", "1,234,500", "1,234,500,000"} <= shapes(1_234_500_000)
    assert "1,235" not in shapes(1_234_500_000)


def test_find_line_needs_both_years_in_one_table_row():
    page = "<table><tr><td><p>Net sales</p></td><td>1,234.5</td><td>1,100.0</td></tr><tr><td>Other</td><td>1,234.5</td></tr></table>"
    assert find_line(to_lines(page), 1_234_500_000, 1_100_000_000).startswith("Net sales")
    assert find_line(to_lines(page), 1_234_500_000, 1_000_000_000) is None


def test_line_breaks_in_the_source_do_not_split_a_row():
    page = "<table><tr><td>Net\nsales</td>\n<td>1,234.5</td>\n<td>\n1,100.0</td></tr></table>"
    assert find_line(to_lines(page), 1_234_500_000, 1_100_000_000) == "Net sales 1,234.5 1,100.0"
