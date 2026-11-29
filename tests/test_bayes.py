"""Pure math tests on a tiny synthetic model (PLAN.md principle 2: the algorithm computes).
Independent of engine/model_data.py so these pin down the formulas themselves."""

import math

from engine import bayes

DISEASES = [
    {"id": "a", "prior": 0.5},
    {"id": "b", "prior": 0.5},
]
EVIDENCES_BY_ID = {
    "e": {"id": "e", "type": "binary"},
    "cat": {"id": "cat", "type": "categorical", "options": [{"value": "x"}, {"value": "y"}]},
}
LIKELIHOODS = {
    "a": {"e": 0.9, "cat=x": 0.8, "cat=y": 0.2},
    "b": {"e": 0.1, "cat=x": 0.3, "cat=y": 0.7},
}


def test_equal_prior_and_no_evidence_gives_50_50():
    post = bayes.posterior({}, DISEASES, EVIDENCES_BY_ID, LIKELIHOODS)
    assert math.isclose(post["a"], 0.5, abs_tol=1e-9)
    assert math.isclose(post["b"], 0.5, abs_tol=1e-9)


def test_evidence_shifts_posterior_towards_matching_disease():
    post = bayes.posterior({"e": True}, DISEASES, EVIDENCES_BY_ID, LIKELIHOODS)
    assert post["a"] > 0.8
    assert post["a"] > post["b"]


def test_match_drops_prior_but_posterior_uses_it():
    skewed = [{"id": "a", "prior": 0.9}, {"id": "b", "prior": 0.1}]
    match = bayes.posterior({}, skewed, EVIDENCES_BY_ID, LIKELIHOODS, use_prior=False)
    probability = bayes.posterior({}, skewed, EVIDENCES_BY_ID, LIKELIHOODS, use_prior=True)
    assert math.isclose(match["a"], match["b"], abs_tol=1e-9)  # no evidence yet -> match is 50/50 regardless of prior
    assert probability["a"] > probability["b"]  # but probability already reflects prevalence


def test_entropy_zero_when_certain():
    assert bayes.entropy({"a": 1.0, "b": 0.0}) == 0.0
    assert bayes.entropy({"a": 0.5, "b": 0.5}) > 0.9


def test_expected_info_gain_prefers_discriminative_evidence():
    useless = {"id": "useless", "type": "binary"}
    likelihoods = dict(LIKELIHOODS)
    likelihoods["a"] = dict(likelihoods["a"], useless=0.5)
    likelihoods["b"] = dict(likelihoods["b"], useless=0.5)
    evidences = dict(EVIDENCES_BY_ID, useless=useless)
    base_scores = bayes.log_scores({}, DISEASES, evidences, likelihoods)
    base_post = bayes.normalize(base_scores)
    gain_e = bayes.expected_info_gain(base_post, base_scores, DISEASES, likelihoods, evidences["e"])
    gain_useless = bayes.expected_info_gain(base_post, base_scores, DISEASES, likelihoods, useless)
    assert gain_e > gain_useless
    assert math.isclose(gain_useless, 0.0, abs_tol=1e-9)


def test_expected_info_gain_matches_recomputing_from_scratch():
    # the incremental base_posterior/base_log_scores path must agree with a plain posterior()
    # call on the same answers - this is the optimization ziadosti/2235-... asked for.
    answered = {"cat": "x"}
    base_scores = bayes.log_scores(answered, DISEASES, EVIDENCES_BY_ID, LIKELIHOODS)
    base_post = bayes.normalize(base_scores)
    direct_scores = bayes.log_scores(answered, DISEASES, EVIDENCES_BY_ID, LIKELIHOODS)
    assert base_scores == direct_scores
    gain = bayes.expected_info_gain(base_post, base_scores, DISEASES, LIKELIHOODS, EVIDENCES_BY_ID["e"])
    expected_entropy = 0.0
    for value in (True, False):
        combined = dict(answered, e=value)
        p_value = sum(
            base_post[d["id"]] * bayes.evidence_prob(LIKELIHOODS[d["id"]], EVIDENCES_BY_ID["e"], value)
            for d in DISEASES
        )
        new_post = bayes.posterior(combined, DISEASES, EVIDENCES_BY_ID, LIKELIHOODS)
        expected_entropy += p_value * bayes.entropy(new_post)
    assert math.isclose(gain, bayes.entropy(base_post) - expected_entropy, abs_tol=1e-9)


def test_none_answer_is_ignored_not_treated_as_false():
    # "I don't know" (value=None, supported by app/main.py's answer endpoint) must leave the
    # posterior exactly as if that evidence had never been answered - not silently become "no".
    unanswered = bayes.posterior({}, DISEASES, EVIDENCES_BY_ID, LIKELIHOODS)
    dont_know = bayes.posterior({"e": None}, DISEASES, EVIDENCES_BY_ID, LIKELIHOODS)
    answered_false = bayes.posterior({"e": False}, DISEASES, EVIDENCES_BY_ID, LIKELIHOODS)
    assert dont_know == unanswered
    assert dont_know != answered_false
    assert bayes.why_contributions("a", {"e": None}, DISEASES, EVIDENCES_BY_ID, LIKELIHOODS) == []


def test_why_contribution_sign_matches_direction_of_evidence():
    why_a = bayes.why_contributions("a", {"e": True}, DISEASES, EVIDENCES_BY_ID, LIKELIHOODS)
    why_b = bayes.why_contributions("b", {"e": True}, DISEASES, EVIDENCES_BY_ID, LIKELIHOODS)
    assert why_a[0]["evidence"] == "e" and why_a[0]["effect"] > 0  # e=True points towards "a"
    assert why_b[0]["effect"] < 0  # and away from "b"


def test_multi_evidence_with_many_options_does_not_get_a_nonsensical_perfect_gain():
    # "all options selected" / "none selected" (the only 2 branches before this fix) both
    # underflow to ~0 probability once there are enough options, silently returning base_entropy
    # itself - "this single question resolves everything". Reproduces the real DDXPlus shape
    # (E_57 "where does the pain radiate", 165 location options).
    many_opts = [{"value": f"loc{i}"} for i in range(165)]
    wide = {"id": "where", "type": "multi", "options": many_opts}
    likelihoods = {
        "a": {**LIKELIHOODS["a"], **{f"where=loc{i}": 0.3 for i in range(165)}},
        "b": {**LIKELIHOODS["b"], **{f"where=loc{i}": 0.3 for i in range(165)}},
    }
    evidences = dict(EVIDENCES_BY_ID, where=wide)
    base_post = bayes.posterior({}, DISEASES, evidences, likelihoods)
    base_scores = bayes.log_scores({}, DISEASES, evidences, likelihoods)
    base_entropy = bayes.entropy(base_post)
    gain = bayes.expected_info_gain(base_post, base_scores, DISEASES, likelihoods, wide)
    assert 0 <= gain < base_entropy - 0.01  # must NOT equal base_entropy (the old bug)
