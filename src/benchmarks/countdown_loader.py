from src.schemas.problem import Problem

_VERIFIED_PROBLEMS = [
    (1,  [1, 2, 3, 4], 10, "1 + 2 + 3 + 4"),
    (2,  [1, 2, 3, 4], 24, "1 * 2 * 3 * 4"),
    (3,  [2, 3, 5, 7], 28, "(2 + 5) * 3 + 7"),
    (4,  [2, 3, 6, 8], 18, "(8 - 2) * (6 - 3)"),
    (5,  [1, 5, 6, 8], 42, "(1 + 5) * 8 - 6"),
    (6,  [2, 4, 6, 8], 12, "(2 + 4) * (8 - 6)"),
    (7,  [3, 4, 5, 6], 41, "(3 + 6) * 5 - 4"),
    (8,  [2, 5, 7, 9], 54, "(9 - 2) * 7 + 5"),
    (9,  [1, 3, 7, 9], 23, "(1 + 9) * 3 - 7"),
    (10, [2, 6, 7, 8], 38, "(7 - 2) * 6 + 8"),
    (11, [4, 5, 6, 9], 45, "(4 + 5) * 6 - 9"),
    (12, [1, 2, 5, 10], 53, "(1 + 10) * 5 - 2"),
    (13, [3, 5, 7, 8], 48, "(3 + 5) * 7 - 8"),
    (14, [2, 4, 7, 9], 35, "(9 - 2) * 4 + 7"),
    (15, [1, 6, 8, 9], 58, "(9 - 1) * 8 - 6"),
    (16, [3, 3, 7, 8], 41, "(3 + 3) * 8 - 7"),
    (17, [5, 5, 6, 7], 54, "(5 + 7) * 5 - 6"),
    (18, [2, 3, 4, 8], 45, "(2 + 4) * 8 - 3"),
    (19, [1, 4, 5, 9], 50, "(1 + 4) * 9 + 5"),
    (20, [3, 6, 7, 8], 35, "(6 + 8) * 3 - 7"),
]


def load_countdown_pilot_problems() -> list[Problem]:
    problems = []
    for idx, numbers, target, expr in _VERIFIED_PROBLEMS:
        problems.append(Problem(
            problem_id=f"countdown_{idx:04d}",
            benchmark="countdown",
            prompt=(
                f"Use the numbers {', '.join(str(n) for n in numbers)} exactly once "
                f"with +, -, *, /, and parentheses to make {target}. "
                f"Return only the final JSON format requested by the system."
            ),
            ground_truth=target,
            metadata={
                "target": target,
                "numbers": numbers,
                "known_solution": expr,
            },
        ))
    return problems
