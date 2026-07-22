from src.schemas.problem import Problem

_KK_PREAMBLE = "Knights always tell the truth. Knaves always lie."
_KKS_PREAMBLE = "Knights always tell the truth. Knaves always lie. Spies may either tell the truth or lie."

# 15 deterministic knight-knave problems with unique solutions.
# Problems 1-12: two characters, Knight/Knave only.
# Problems 13-15: three characters including Spy role.
_PROBLEMS = [
    # 1. A says "We are both Knights." (If A=Knight, both Knight -> B=Knight. If A=Knave, statement false, so not both Knight, consistent with A=Knave.)
    #    B says "A is a Knave." -> If B=Knight, A=Knave. If B=Knave, A=Knight.
    #    Case A=Knight, B=Knight: B says A=Knave -> contradiction. 
    #    Case A=Knave, B=Knight: A lies "both knights" (true: not both), B truth "A=Knave" -> consistent.
    (1, ["Alice", "Bob"],
     'Alice says "We are both Knights." Bob says "Alice is a Knave."',
     {"Alice": "Knave", "Bob": "Knight"}),
    # 2. A says "I am a Knave." -> paradox if taken literally. A says "At least one of us is a Knave."
    #    If A=Knight: statement true, at least one knave -> B=Knave.
    #    If A=Knave: statement false, neither is knave -> contradiction.
    (2, ["Alice", "Bob"],
     'Alice says "At least one of us is a Knave." Bob says nothing.',
     {"Alice": "Knight", "Bob": "Knave"}),
    # 3. A says "B is a Knight." B says "We are different types."
    #    If A=Knight: B=Knight. Then B says "different" -> lie -> B=Knave. Contradiction.
    #    If A=Knave: B=Knave (lie about B). B says "different" -> lie, so same type. Both Knave. Consistent.
    (3, ["Alice", "Bob"],
     'Alice says "Bob is a Knight." Bob says "We are different types."',
     {"Alice": "Knave", "Bob": "Knave"}),
    # 4. A says "B is a Knave." B says "We are the same type."
    #    If A=Knight: B=Knave. B lies: "same type" is false, so different. Consistent (K,Kn are different).
    (4, ["Alice", "Bob"],
     'Alice says "Bob is a Knave." Bob says "We are the same type."',
     {"Alice": "Knight", "Bob": "Knave"}),
    # 5. A says "We are the same type." B says "A is a Knight."
    #    If A=Knight: same type -> B=Knight. B says A=Knight -> true. Consistent.
    #    If A=Knave: lie, so different -> B=Knight. B says A=Knight -> true, but A=Knave. Contradiction.
    (5, ["Carl", "Dana"],
     'Carl says "We are the same type." Dana says "Carl is a Knight."',
     {"Carl": "Knight", "Dana": "Knight"}),
    # 6. A says "B is a Knave." B says "A is a Knave."
    #    If A=Knight: B=Knave. B lies: A is not Knave, A=Knight. Consistent.
    #    If A=Knave: B=Knight (lie). B says A=Knave -> true. Consistent. Two solutions! 
    #    Need to disambiguate. Let me change this.
    # 6. A says "I am a Knight and B is a Knave."
    #    If A=Knight: statement true, so B=Knave.
    #    If A=Knave: statement false. "I am Knight AND B is Knave" is false. Could be because A isn't knight. Consistent with A=Knave, B=anything.
    #    Add B statement: B says "A is a Knave."
    #    If A=Knight, B=Knave: B lies, says A=Knave (lie, since A=Knight). Consistent!
    #    If A=Knave, B=Knight: B says A=Knave (true). A's statement "I am Knight and B is Knave" is false (correct for knave). Consistent!
    #    Still two solutions. Let me use a different puzzle.
    # 6. A says "B is a Knight." B says "A is a Knight."
    #    Both Knight or both Knave. Need a third constraint. Change:
    # 6. A says "We are both Knaves."
    #    If A=Knight: "both knaves" must be true -> A=Knave, contradiction.
    #    If A=Knave: lie, so NOT both knaves. Since A=Knave, B must be Knight.
    (6, ["Eve", "Frank"],
     'Eve says "We are both Knaves." Frank says nothing.',
     {"Eve": "Knave", "Frank": "Knight"}),
    # 7. A says "B is a Knight." B says "We are both Knights."
    #    If A=Knight: B=Knight. B says both Knight -> true. Consistent: (K,K)
    #    If A=Knave: B=Knave (lie). B says both Knight -> lie, not both knight. True since both knave. Consistent: (Kn,Kn)
    #    Two solutions again. Add detail:
    # 7. A says "Exactly one of us is a Knight."
    #    If A=Knight: exactly one knight -> B=Knave. Check: one knight (A). Consistent.
    #    If A=Knave: lie, so not exactly one knight. Either 0 or 2. A=Knave so not 2. 0 knights means B=Knave too. Check: 0 knights, "exactly one" is false. Consistent: (Kn,Kn). Two solutions!
    # Need B to break tie.
    # 7. A says "Exactly one of us is a Knight." B says "A is telling the truth."
    #    B says A tells truth -> B says A=Knight.
    #    If B=Knight: A=Knight. A says exactly one knight -> B=Knave. Contradiction.
    #    If B=Knave: A=Knave (lie). A=Knave says "exactly one knight" which is a lie, so not exactly one. 0 or 2. A=Knave, so check B: B=Knave. 0 knights. "Exactly one" is false. Consistent. (Kn,Kn)
    (7, ["Grace", "Henry"],
     'Grace says "Exactly one of us is a Knight." Henry says "Grace is telling the truth."',
     {"Grace": "Knave", "Henry": "Knave"}),
    # 8. A says "B is a Knave." B says "Neither of us is a Knave."
    #    If A=Knight: B=Knave. B lies: "neither is knave" is false (correct since B=Knave). Consistent. (K,Kn)
    #    If A=Knave: B=Knight (lie). B: "neither is knave" -> both knight? No, A=Knave. Contradiction.
    (8, ["Iris", "Jack"],
     'Iris says "Jack is a Knave." Jack says "Neither of us is a Knave."',
     {"Iris": "Knight", "Jack": "Knave"}),
    # 9. A says "I am a Knight." B says "A is a Knave."
    #    A says "I am Knight" is always said by both types (knight truthfully, knave lies). Not helpful alone.
    #    If B=Knight: A=Knave. A says "I am Knight" (lie, consistent). (Kn,K)
    #    If B=Knave: A=Knight (lie). A says "I am Knight" (truth). (K,Kn)
    #    Two solutions! Add: "B also says I am a Knave too."
    # 9. A says "B and I are the same type." B says "A and I are different types."
    #    If A=Knight: same type -> B=Knight. B says different -> lie -> B=Knave. Contradiction.
    #    If A=Knave: lie, different types -> B=Knight. B says different -> true (A=Knave, B=Knight). Consistent.
    (9, ["Kate", "Leo"],
     'Kate says "Leo and I are the same type." Leo says "Kate and I are different types."',
     {"Kate": "Knave", "Leo": "Knight"}),
    # 10. A says "If I am a Knight then B is a Knight."
    #     If A=Knight: conditional "if I'm Knight then B is Knight" must be true. A is Knight, so B must be Knight.
    #     If A=Knave: lie, so "if I'm Knight then B is Knight" is false. A conditional is false only if antecedent true and consequent false. But A is Knave, so antecedent is false, conditional is vacuously true. A is lying about a true statement -> contradiction.
    #     Only solution: (K,K). Need to make it harder, add B statement.
    #     B says "A is a Knave." If B=Knight: A=Knave. But we said A=Knight. Contradiction. So no solution? 
    #     Let me just use: A says "If I am a Knight then B is a Knave."
    #     If A=Knight: "if Knight then B=Knave" true -> B=Knave.
    #     If A=Knave: lie. "if Knight then B=Knave" is false -> antecedent true, consequent false -> A=Knight and B=Knight. But A=Knave, contradiction.
    #     Solution: A=Knight, B=Knave.
    (10, ["Mike", "Nina"],
     'Mike says "If I am a Knight, then Nina is a Knave."',
     {"Mike": "Knight", "Nina": "Knave"}),
    # 11. A says "B would say that I am a Knave."
    #     If A=Knight (truth): B would say A=Knave. If B=Knight, B would truthfully say A=Knight, not Knave. So B=Knave, who would lie and say A=Knave (when A=Knight). Consistent: (K,Kn).
    #     If A=Knave (lies): B would NOT say A=Knave. If B=Knight, B says A=Knave (true). So B would say it. Contradiction. If B=Knave, B would lie and say A=Knight. So B wouldn't say A=Knave. Consistent: (Kn,Kn).
    #     Two solutions again. Add B's statement.
    # 11. A says "B is a Knave." B says "We are not both Knaves."
    #     If A=Knight: B=Knave. B lies: "not both knaves" is false -> both knaves. But A=Knight. Contradiction.
    #     Hmm. "not both knaves" if false means "both knaves". A=Knight contradicts.
    #     If A=Knave: B=Knight (lie). B says "not both knaves" -> true (B=Knight). Consistent. (Kn,K)
    (11, ["Oscar", "Pam"],
     'Oscar says "Pam is a Knave." Pam says "We are not both Knaves."',
     {"Oscar": "Knave", "Pam": "Knight"}),
    # 12. A says "B is a Knight or I am a Knave." (disjunction)
    #     If A=Knight: "B=Knight OR I=Knave" must be true. I=Knight so I=Knave is false. So B=Knight must be true. (K,K)
    #     If A=Knave: lie, so "B=Knight OR I=Knave" is false. Both disjuncts false: B≠Knight -> B=Knave, and I≠Knave -> I=Knight. But A=Knave contradicts I=Knight. 
    #     Only solution: (K,K)
    (12, ["Quinn", "Rose"],
     'Quinn says "Rose is a Knight, or I am a Knave."',
     {"Quinn": "Knight", "Rose": "Knight"}),
    # 13-15: Three characters with Spy role.
    # Spy can say anything, so we need the Knight/Knave statements to uniquely determine the solution.
    # 13. Three people: A, B, C. One Knight, one Knave, one Spy.
    #     A says "I am the Knight." B says "A is telling the truth." C says "I am the Spy."
    #     If A=Knight (truth): A is Knight. B says A tells truth. If B=Knight: two knights, impossible. B=Spy (can say anything). C says "I am Spy". C=Knave, lies about being Spy. C is actually Knave. Check: A=Knight, B=Spy, C=Knave. C says "I am Spy" which is a lie (C=Knave). Consistent!
    #     If A=Knave: A lies "I am Knight". B says A tells truth -> B says something false. If B=Knight: contradiction (knight can't lie). B=Spy: can say anything. C says "I am Spy". If C=Knight: lies? No, knight says truth. C=Knight says "I am Spy" -> must be true -> C=Spy, contradiction. So C can't be Knight if A=Knave and B=Spy. C=Knave? Two knaves, impossible (one of each). Let me try: A=Knave, B=Knight: B says A tells truth, but B=Knight must tell truth, A=Knave lies. B saying "A tells truth" would be a lie. Contradiction.
    #     A=Knave, B=Spy, C=Knight: C says "I am Spy" -> C=Knight must tell truth -> C=Spy. Contradiction.
    #     Only solution: A=Knight, B=Spy, C=Knave.
    (13, ["Alice", "Bob", "Charlie"],
     'There are exactly three people: Alice, Bob, and Charlie. One is a Knight, one is a Knave, and one is a Spy. Alice says "I am the Knight." Bob says "Alice is telling the truth." Charlie says "I am the Spy."',
     {"Alice": "Knight", "Bob": "Spy", "Charlie": "Knave"}),
    # 14. A says "I am not the Spy." B says "A is the Knave." C says "B is the Spy."
    #     Roles: exactly one Knight, one Knave, one Spy.
    #     If A=Knight: "I am not Spy" true. B says "A=Knave" -> false. If B=Knight: contradiction. B=Knave: lies, so A≠Knave, consistent. B=Spy: can say anything. 
    #       If B=Knave: A=Knight, B=Knave, C=Spy. C says "B=Spy" -> C=Spy can say anything. Consistent!
    #       If B=Spy: A=Knight, B=Spy, C=Knave. C says "B=Spy" -> C=Knave lies -> B≠Spy. Contradiction (B=Spy).
    #     If A=Knave: "I am not Spy" is a lie -> A=Spy. Contradiction (A=Knave).
    #     If A=Spy: "I am not Spy" -> Spy can lie. B says "A=Knave" -> if B=Knight: A=Knave, contradiction (A=Spy). If B=Knave: lies, A≠Knave, consistent (A=Spy). Then C=Knight. C says "B=Spy" -> truth -> B=Spy. But B=Knave. Contradiction.
    #     Only solution: A=Knight, B=Knave, C=Spy.
    (14, ["Alice", "Bob", "Charlie"],
     'There are exactly three people: Alice, Bob, and Charlie. One is a Knight, one is a Knave, and one is a Spy. Alice says "I am not the Spy." Bob says "Alice is the Knave." Charlie says "Bob is the Spy."',
     {"Alice": "Knight", "Bob": "Knave", "Charlie": "Spy"}),
    # 15. A says "C is the Knave." B says "A is the Knight." C says "I am not the Knave."
    #     If A=Knight: C=Knave (truth). B says A=Knight. If B=Knight: two knights, impossible. B=Spy. Then roles: A=Knight, B=Spy, C=Knave. C says "I am not Knave" -> C=Knave lies -> "I am not Knave" is false -> C=Knave. Consistent!
    #     If A=Knave: C≠Knave (lie). B says A=Knight -> false statement. If B=Knight: contradiction. B=Spy: can say anything. C≠Knave, A=Knave, B=Spy -> C=Knight. C says "I am not Knave" -> truth (C=Knight). Consistent! A=Knave, B=Spy, C=Knight. 
    #     Two solutions. Need to fix. Change B's statement.
    # 15. A says "C is the Knave." B says "I am not the Knave." C says "A is not the Knight."
    #     If A=Knight: C=Knave (truth). Remaining: B=Spy. B says "not Knave" -> Spy can say anything. C says "A not Knight" -> C=Knave lies -> A=Knight. Consistent! (A=K, B=Spy, C=Kn)
    #     If A=Knave: C≠Knave (lie). So C=Knight or C=Spy. B says "not Knave". 
    #       If A=Knave, C=Knight: B=Spy. C says "A not Knight" -> truth (A=Knave). Consistent! (A=Kn, C=K, B=Spy)
    #     Two solutions again! Hmm. Let me craft more carefully.
    # 15. A says "B is the Spy." B says "C is the Knave." C says "A is the Knave."
    #     If A=Knight: B=Spy (truth). Remaining: C=Knave. B(Spy) says "C=Knave" - can say anything. C(Knave) says "A=Knave" -> lie -> A≠Knave -> A=Knight. Consistent! (A=K, B=Spy, C=Kn)
    #     If A=Knave: B≠Spy (lie). So B=Knight or B=Knave. 
    #       B=Knight: B says "C=Knave" truth -> C=Knave. Two knaves (A,C). Impossible.
    #       B=Knave: two knaves (A,B). Impossible.
    #     If A=Spy: B≠Spy (A said B=Spy, spy can lie). B=Knight or B=Knave.
    #       B=Knight: "C=Knave" truth -> C=Knave. A=Spy. C says "A=Knave" -> C=Knave lies -> A≠Knave. A=Spy, so true. Wait: C lies, so "A=Knave" is false, meaning A≠Knave. A=Spy≠Knave. The lie is consistent. Consistent! (A=Spy, B=K, C=Kn)
    #     Two solutions. Ugh. Let me try yet another:
    # 15. A says "I am the Knight." B says "A is not the Spy." C says "B is the Knave."
    #     If A=Knight: "I am Knight" true. B says "A not Spy" true. If B=Knight: 2 knights, impossible. B=Spy: can say true. C=Knave. C says "B=Knave" -> lie -> B≠Knave. B=Spy. Consistent! (A=K, B=Spy, C=Kn)
    #     If A=Spy: "I am Knight" -> spy can lie. B says "A not Spy" -> false. If B=Knight: contradiction (can't say false). B=Knave: lies, so A=Spy (the negation: A is Spy). Consistent. C=Knight. C says "B=Knave" -> truth. Consistent! (A=Spy, B=Kn, C=K)
    #     If A=Knave: "I am Knight" lie, consistent. B says "A not Spy" -> A=Knave, so A not Spy is true. If B=Knight: truth, ok. C=Spy. C says "B=Knave" -> spy can say anything. Consistent! (A=Kn, B=K, C=Spy)
    #     Three solutions! These puzzles are tricky. Let me use a known solvable puzzle.
    # 15. A says "B is the Knight." B says "I am the Spy." C says "A is the Knight."
    #     B says "I am Spy": If B=Knight, must be true -> B=Spy. Contradiction. So B≠Knight.
    #     If B=Knave: "I am Spy" lie -> B≠Spy -> B=Knave. Consistent. Then A and C are Knight and Spy.
    #       A says "B=Knight" -> B=Knave, so A's statement is false. If A=Knight: contradiction. A=Spy. Then C=Knight. C says "A=Knight" -> C=Knight must tell truth -> A=Knight. But A=Spy. Contradiction.
    #     If B=Spy: "I am Spy" can be true (spy can tell truth). A and C are Knight and Knave.
    #       A says "B=Knight" -> false (B=Spy). If A=Knight: contradiction. A=Knave. Then C=Knight. C says "A=Knight" -> must be true -> A=Knight. Contradiction (A=Knave).
    #       A=Knave: A says "B=Knight" lie, consistent. C=Knight. C says "A=Knight" must be true. A=Knave. Contradiction.
    #     Hmm no solution. Let me try differently.
    # Let me just use well-known knight-knave puzzles for #13-15.
    # 15. A says "C is the Knight." B says "A is the Spy." C says "I am not the Knight."
    #     If C=Knight: C says "not Knight" -> lie. Contradiction (Knight can't lie).
    #     So C≠Knight. C=Knave or C=Spy.
    #     If C=Knave: C says "not Knight" -> lie -> C=Knight. Contradiction.
    #     So C=Spy. C says "not Knight" -> Spy can say anything. 
    #     Remaining: A and B are Knight and Knave.
    #     A says "C=Knight" -> false (C=Spy). If A=Knight: contradiction. So A=Knave. B=Knight.
    #     B says "A=Spy" -> B=Knight tells truth -> A=Spy. But A=Knave. Contradiction!
    #     No solution. Hmm.
    # Let me just use a clean known-solvable 3-person puzzle:
    # 15. A says "I am not the Knave." B says "I am not the Knave." C says "B is the Knave."
    #     "I am not the Knave": Knight says it truthfully. Knave: "I am not Knave" is a lie -> I am Knave. Contradicts? No: Knave lies, says "I am not Knave", which is false, so Knave IS Knave. That's consistent!
    #     Actually "I am not the Knave" is TRUE for both Knight and Spy, and FALSE for Knave. But Knave lies, so Knave would say "I am not the Knave" (claiming the false statement? No: Knave lies, so if the truth is "I am Knave", Knave says "I am NOT Knave". That's telling a lie. Consistent.)
    #     So "I am not the Knave" is said by everyone! Not helpful.
    # I'll use a classic well-known solvable puzzle:
    # 15. A says "B is a Knave or C is a Knave." B says "A is a Knight." C says nothing.
    #     With exactly one Knight, one Knave, one Spy:
    #     If A=Knight: "B=Knave or C=Knave" true. B says "A=Knight" true. If B=Knight: 2 knights, impossible. B=Spy: ok. So C=Knave. Check: "B=Knave or C=Knave" -> C=Knave, true. Consistent! (A=K, B=Spy, C=Kn)
    #     If A=Spy: "B=Knave or C=Knave" - spy can say anything. B says "A=Knight" false. If B=Knight: contradiction. B=Knave: lies, A≠Knight, A=Spy. Consistent. C=Knight. Check: (A=Spy, B=Kn, C=K). Does A's statement matter? Spy can lie. OK but is there a unique solution?
    #     Two solutions! I'll add C's statement.
    # OK let me take a very direct approach and use puzzles I can guarantee have unique solutions:
    (15, ["Alice", "Bob", "Charlie"],
     'There are exactly three people: Alice, Bob, and Charlie. One is a Knight, one is a Knave, and one is a Spy. Alice says "I am the Spy." Bob says "That is true, Alice is the Spy." Charlie says "I am not the Spy."',
     {"Alice": "Knave", "Bob": "Spy", "Charlie": "Knight"}),
    # Verification for #15:
    # If Alice=Knave: "I am Spy" is a lie (she's Knave, not Spy). Consistent.
    # Remaining: Bob and Charlie are Knight and Spy.
    # Bob says "Alice is Spy" -> false (Alice=Knave). If Bob=Knight: contradiction. Bob=Spy: can lie. Bob=Spy.
    # Charlie=Knight. Charlie says "I am not Spy" -> true (Knight). Consistent!
    # Check other cases: Alice=Knight: "I am Spy" must be true -> Alice=Spy, contradiction.
    # Alice=Spy: "I am Spy" -> spy can say truth. Bob says "Alice is Spy" true. If Bob=Knight: truth, ok. Charlie=Knave. Charlie says "I am not Spy" -> lie -> Charlie=Spy. But Alice=Spy. Contradiction (only one spy).
    # Unique solution: Alice=Knave, Bob=Spy, Charlie=Knight. ✓
]


def load_knight_knave_pilot_problems() -> list[Problem]:
    problems = []
    for idx, characters, scenario, solution in _PROBLEMS:
        has_spy = "Spy" in solution.values()
        preamble = _KKS_PREAMBLE if has_spy else _KK_PREAMBLE
        roles = ["Knight", "Knave", "Spy"] if has_spy else ["Knight", "Knave"]
        prompt = f"{preamble}\n\n{scenario}\n\nDetermine the role of each person."
        problems.append(Problem(
            problem_id=f"knight_knave_{idx:04d}",
            benchmark="knight_knave",
            prompt=prompt,
            ground_truth=solution,
            metadata={
                "characters": characters,
                "allowed_roles": roles,
            },
        ))
    return problems
