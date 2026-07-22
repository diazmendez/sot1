from src.schemas.problem import Problem


def load_bbh_logical_deduction_pilot_problems() -> list[Problem]:
    data = [
        (1, "The following paragraphs each describe a set of three objects arranged in a fixed order. The statements are logically consistent.\n\nOn a shelf, there are three books: a red book, a blue book, and a green book. The blue book is to the left of the green book. The red book is to the left of the blue book.\n\nWhich book is in the middle?",
         {"A": "The red book", "B": "The blue book", "C": "The green book", "D": "Cannot be determined"}, "B"),
        (2, "The following paragraphs each describe a set of three objects arranged in a fixed order. The statements are logically consistent.\n\nIn a row, there are three animals: a cat, a dog, and a bird. The dog is to the right of the bird. The cat is to the right of the dog.\n\nWhich animal is in the middle?",
         {"A": "The cat", "B": "The dog", "C": "The bird", "D": "Cannot be determined"}, "B"),
        (3, "The following paragraphs each describe a set of three objects arranged in a fixed order. The statements are logically consistent.\n\nOn a table, there are three cups: a white cup, a yellow cup, and a black cup. The yellow cup is to the right of the white cup. The black cup is to the left of the white cup.\n\nWhich cup is on the far right?",
         {"A": "The white cup", "B": "The yellow cup", "C": "The black cup", "D": "Cannot be determined"}, "B"),
        (4, "The following paragraphs each describe a set of four objects arranged in a fixed order. The statements are logically consistent.\n\nIn a line, there are four people: Alice, Bob, Carol, and Dave. Bob is to the right of Alice. Carol is to the right of Bob. Dave is to the left of Alice.\n\nWho is second from the left?",
         {"A": "Alice", "B": "Bob", "C": "Carol", "D": "Dave"}, "A"),
        (5, "The following paragraphs each describe a set of three objects arranged in a fixed order. The statements are logically consistent.\n\nOn a desk, there are three pencils: a short pencil, a medium pencil, and a long pencil. The medium pencil is shorter than the long pencil. The short pencil is shorter than the medium pencil.\n\nWhich pencil is the longest?",
         {"A": "The short pencil", "B": "The medium pencil", "C": "The long pencil", "D": "Cannot be determined"}, "C"),
        (6, "The following paragraphs each describe a set of three objects arranged in a fixed order. The statements are logically consistent.\n\nIn a parking lot, there are three cars: a sedan, an SUV, and a truck. The SUV is to the left of the truck. The sedan is to the right of the truck.\n\nWhich vehicle is on the far left?",
         {"A": "The sedan", "B": "The SUV", "C": "The truck", "D": "Cannot be determined"}, "B"),
        (7, "The following paragraphs each describe a set of three objects arranged in a fixed order. The statements are logically consistent.\n\nOn a rack, there are three coats: a leather coat, a wool coat, and a denim coat. The wool coat is to the right of the leather coat. The denim coat is to the right of the wool coat.\n\nWhich coat is on the far left?",
         {"A": "The leather coat", "B": "The wool coat", "C": "The denim coat", "D": "Cannot be determined"}, "A"),
        (8, "The following paragraphs each describe a set of four objects arranged in a fixed order. The statements are logically consistent.\n\nOn a shelf, there are four boxes: a red box, a blue box, a green box, and a yellow box. The blue box is to the right of the red box. The green box is to the right of the blue box. The yellow box is to the left of the red box.\n\nWhich box is second from the right?",
         {"A": "The red box", "B": "The blue box", "C": "The green box", "D": "The yellow box"}, "B"),
    ]
    problems = []
    for idx, prompt, options, answer in data:
        option_text = "\n".join(f"({k}) {v}" for k, v in options.items())
        full_prompt = f"{prompt}\n\nOptions:\n{option_text}"
        problems.append(Problem(
            problem_id=f"bbh_logical_deduction_{idx:04d}",
            benchmark="bbh_logical_deduction",
            prompt=full_prompt,
            ground_truth=answer,
            metadata={"answer_type": "multiple_choice", "options": options},
        ))
    return problems


def load_bbh_web_of_lies_pilot_problems() -> list[Problem]:
    data = [
        (1, "Alice tells the truth. Bob tells the truth. Bob says Alice tells the truth. Does Bob tell the truth?", "yes"),
        (2, "Alice tells the truth. Bob lies. Bob says Alice tells the truth. Does Bob tell the truth?", "no"),
        (3, "Alice lies. Bob tells the truth. Bob says Alice lies. Does Bob tell the truth?", "yes"),
        (4, "Alice lies. Bob lies. Bob says Alice tells the truth. Does Bob tell the truth?", "no"),
        (5, "Alice tells the truth. Bob tells the truth. Charlie lies. Charlie says Bob tells the truth. Does Charlie tell the truth?", "no"),
        (6, "Alice lies. Bob lies. Charlie tells the truth. Charlie says Alice lies. Does Charlie tell the truth?", "yes"),
        (7, "Alice tells the truth. Bob lies. Charlie tells the truth. Charlie says Bob lies. Does Charlie tell the truth?", "yes"),
    ]
    problems = []
    for idx, prompt, answer in data:
        problems.append(Problem(
            problem_id=f"bbh_web_of_lies_{idx:04d}",
            benchmark="bbh_web_of_lies",
            prompt=f"{prompt}\n\nAnswer yes or no.",
            ground_truth=answer,
            metadata={"answer_type": "binary", "allowed_answers": ["yes", "no"]},
        ))
    return problems
