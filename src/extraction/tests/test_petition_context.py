"""Tests for petition context detection (petition under / pursuant to)."""

import pytest

from src.extraction.petition_context import get_petition_context


# petition_under
@pytest.mark.parametrize(
    "text,expected",
    [
        ("petitions filed under 37 CFR 1.137.", "petition_under"),
        ("terminated under 37 CFR1.957(b) or limited under 37 CFR 1.957(c).", "petition_under"),
        ("terminated under 37 CFR 1.550(d). 37 CFR 1.137(b) states the petition", "petition_under"),
        ("REQUEST UNDER 35 U.S.C. § 325(d) AND UNDER 37 C.F.R. § 1.183 TO WAIVE", "petition_under"),
        ("has been appropriately filed under 37 CFR 1.182.", "petition_under"),
        ("The Petition Under 37 CFR 1.137(a) is Granted", "petition_under"),
        ("A grantable petition under 37 CFR 1.137 for a reexamination proceeding must", "petition_under"),
        ("patent owner's petition under 37 CFR 1.183", "petition_under"),
        ("petition under 37 C.F.R. § 1.181 to review an", "petition_under"),
        ("petition under 37 CFR 1.182 requesting that the", "petition_under"),
        ("a petition under 37 CFR 1.183 requesting waiver of the provisions", "petition_under"),
        ("Petition to Terminate Reexamination Under 35 U.S.C. § 325(d).", "petition_under"),
        ("consideration under 35 U.S.C. 325(d) is whether the same", "petition_under"),
        ("USPTO Under 37 C.F.R. § 1.183 to Consider Argument", "petition_under"),
        # From user's mostly_correct examples
        ("This is a decision on the petition under 37 CFR 1.181 filed August 7, 2024, requesting that the", "petition_under"),
        ("A petition under 37 CFR 1.181 was filed on April 12, 2023, requesting withdrawal of finality of", "petition_under"),
        ("The instant petition under 37 CFR 1.181 was filed on August 7, 2024.", "petition_under"),
        ("The PTAB has not yet taken jurisdiction of the appeal due to the instant petition under 37 CFR 1.181.", "petition_under"),
        ("and not by way of petition under 37 CFR 1,181, even if a petitioner frames the issues as", "petition_under"),
        ("A petition under 37 CFR 1.59(b) to expunge information submitted under MPEP §", "petition_under"),
        ("(E) the fee as set forth in 37 CFR 1.17(g) for a petition under 37 CFR 1.59(b).", "petition_under"),
        ("on September 14, 2015 along with a petition under 37 CFR 1.59 stating the document was", "petition_under"),
        ("In the interest of justice, the Petition under 37 CFR 41.3 to", "petition_under"),
        ("The petition was filed under 37 C.F.R. § 1.182, which provides for relief outside of the rules", "petition_under"),
        ("However a petition under 37 CFR 1.183 in a", "petition_under"),
        ("Therefore, $1540, the remaining balance of the fee for the present petition under 37 CFR 1.183", "petition_under"),
        ("For the reasons set forth below, the petition under 37 CFR 1.183 is DISMISSED.", "petition_under"),
        ("DECISION ON PETITION UNDER 37 CFR 1,183", "petition_under"),
        ("provided via a petition under 37 CFR 1.182 (with petition fee} for entry and consideration of the", "petition_under"),
        ("The petition under 37 CFR 1.183is DISMISSED,", "petition_under"),
        ("a petition under 37 C.F.R. § 41.3 must be filed within two weeks of", "petition_under"),
        ("reschedule is taken as a petition under 37 C.F.R. § 41.3. The $420 petition", "petition_under"),
        ("patent owner filed a petition entitled Petition Under 37 CFR § 1.182 (the", "petition_under"),
        ("In patent owner's Petition under 37 CFR § 1.182, filed December 17, 2021, the patent owner requests", "petition_under"),
        ("be decided by the Central Reexamination Unit (CRU) by way of a petition under 37 CFR 1.181.", "petition_under"),
        ("petition under 37 CFR 1.181(a)(3) to vacate an ex parte reexamination order as ultra vires.", "petition_under"),
        ("of a petition under 37 CFR 1.182. Thus, each request should have been presented as a separate paper in", "petition_under"),
        ("denied institution on the basis of undesirable, incremental or abusive petitioning under 35 U.S.C. 325(d).", "petition_under"),
        ("of undesirable, incremental or abusive petitioning under 35 U.S.C. 325(d). Accordingly, given the vastly", "petition_under"),
        ("1. Patent owner's December 17, 2021 Petition under 37 CFR § 1.182 requesting that the Office", "petition_under"),
        ("decision denying Patent Owner's Petition Under 37 C.F.R. § 41.3(e), of", "petition_under"),
        ("§ 1.20(c)(6) for the petition under 37 CFR § 1.183 in a reexamination", "petition_under"),
    ],
)
def test_petition_under(text: str, expected: str) -> None:
    assert get_petition_context(text) == expected


# pursuant_to
@pytest.mark.parametrize(
    "text,expected",
    [
        ("$816.00 for a reexamination pursuant 37 C.F.R. § 1.20(c)(6) was charged", "pursuant_to"),
        ("discretion pursuant 35 U.S.C. 325(d) and reject the request.", "pursuant_to"),
        ("which the client must respond, pursuant 37 CFR 11.116.", "pursuant_to"),
        ("fee of $420 pursuantto 37 C.F.R. § 41.20(a) was chargedto Patent Owner's", "pursuant_to"),
        ("the petition fee of $140 pursuantto 37 C.F.R. §1.17(h) appliesto the entry of", "pursuant_to"),
        ("pursuantto 37 C.F.R. § 1.17(g) was charged to Patent Owner's deposit", "pursuant_to"),
        ("pursuant 35 U.S.C. 325(d) and reject the request.", "pursuant_to"),
        ("pursuant_the 35 U.S.C. 325(d), and as a result, the present reexamination", "pursuant_to"),
        ("exercising discretion to reject the request pursuant the 35 U.S.C. 325(d)", "pursuant_to"),
        ("that the proposed grounds of rejection did not raise an SNQ pursuant 35 U.S.C. 303.", "pursuant_to"),
        ("On July 6, 2021, Patent Owner filed a request to reopen prosecution pursuant 37 CFR 41.50(b)(1)", "pursuant_to"),
        ("A. The Analysis Pursuant to 35 U.S.C. 325(d) in Ex Parte Reexamination Proceedings Differs", "pursuant_to"),
        ("would be appropriate to preclude reexamination pursuant to 35 U.S.C. 325(d).", "pursuant_to"),
        ("order pursuant to 37 C.F.R. § 1.181 and U.S.C. § 325(d) to terminate", "pursuant_to"),
        ("pursuant to 35 U.S.C. 325(d).", "pursuant_to"),
        ("the patent is involved and the results of such proceedings pursuant to 37 CFR 1.565", "pursuant_to"),
        ("reexamination pursuant to 35 U.S.C. 305.", "pursuant_to"),
        ("Pursuant to MPEP 2265 (in-part)", "pursuant_to"),
        ("final Office action pursuant to 37 CFR 1.550(b).", "pursuant_to"),
        ("request for ex parte reexamination pursuant to 35 U.S.C. 325(d).", "pursuant_to"),
        ("an analysis pursuant to 35 U.S.C. 325(d) is a factor", "pursuant_to"),
        # pursuant without "to" (space only)
        ("charged pursuant 37 CFR 1.17(g)", "pursuant_to"),
        ("reject pursuant 35 USC 325(d)", "pursuant_to"),
        # pursuant + cite with no space (OCR / inconsistent)
        ("fee pursuant37 C.F.R. § 1.20(a)", "pursuant_to"),
        ("discretion pursuant35 U.S.C. 325(d)", "pursuant_to"),
        ("pursuant37 CFR 1.137", "pursuant_to"),
        ("pursuant35 USC 303", "pursuant_to"),
        ("PURSUANTTO 37 C.F.R. § 1.183", "pursuant_to"),
        # pursuant + cite with no space between number and CFR/USC
        ("fee pursuant 37CFR 1.17", "pursuant_to"),
        ("reject pursuant 35USC 325", "pursuant_to"),
    ],
)
def test_pursuant_to(text: str, expected: str) -> None:
    assert get_petition_context(text) == expected


# in_accordance_with
@pytest.mark.parametrize(
    "text,expected",
    [
        ("in accordance with 37 C.F.R. § 41.50(a)(1). Pursuant", "in_accordance_with"),
    ],
)
def test_in_accordance_with(text: str, expected: str) -> None:
    assert get_petition_context(text) == expected


# citation_only (no petition context)
@pytest.mark.parametrize(
    "text",
    [
        "37 C.F.R. § 1.181 states that the Director may waive.",
        "See 35 U.S.C. § 304 for the statutory basis.",
        "MPEP § 2265 discusses third party requested reexaminations.",
    ],
)
def test_citation_only(text: str) -> None:
    assert get_petition_context(text) == ""


# false_positives: "under" appears but NOT petition context (rejection, submission, etc.)
@pytest.mark.parametrize(
    "text",
    [
        "under 37 CFR 1.530; (2) a rejection of claims 22 and 24 under 35 U.S.C. § 305 as enlarging the",
        "under 35 U.S.C. § 112(a) for failing to comply with the written description requirement",
        "claim amendment overcomes the objections under 37 CFR 1.530.",
        "ground of rejection under 35 U.S.C. § 112(b) against claims 1 through 17 and 21 through 24 as",
        "improper submission under 37 CFR 41.50(b), stating that the claim amendment and evidence",
        "not responsive to the new ground of rejection under 35 U.S.C. § 112(b).",
        "examiner in a notice of improper submission under 37 CFR 41.50(b) issued on August 29, 2022.",
        "not been overcome by the submission under 37 CFR 41.50(b); (3) a rejection of claims 1 through",
        "3 A one-month extension of time under 37 CFR 1.550(c) was requested on March 11, 2022, and granted ina",
        "arguments directed to rejections under 35 U.S.C. § 103(a) extended beyond the scope of limited",
        "See Notice of Improper Submission under 37 CFR 41.50(b), issued on May 12, 2022",
        "Submission under 37 CFR 41,50(b}, issued on August 29, 2022, and Advisory Action",
        "Ex Parte Reexamination 90/011,935 : UNDER 37 C.F.R. § 1.59",
        "applicant under 37 CFR 1.56 or patent owner under 37 CFR 1.555 can be submitted",
        "patentability, or affidavits under 37 CFR 1.131 or 1.132, they will be made of record",
        "(1) Declaration by Dr. Alexandra Katz Under 37 C.F.R. § 1.132",
        "required to be submitted on behalf of a patent applicant under 37 CFR 1.56 or patent owner",
        "under 37 CFR 1.555 can be submitted in accordance with MPEP § 724.02. Neither 37 CFR 1.56",
        "by Dr. Alexandra Katz Under 37 C.F.R. § 1.132 will be made public in the IFW image file",
        "waive/suspend the requirements under 37 C.F.R. §41.47(b) to file the",
        "Filed on: August 5, 2005 : UNDER 37 C.F.R § 1.182",
        "treated under 35 U.S.C. § 112(f) and traversed that interpretation.",
        "Waiver of the rules under 37 CFR 1.183 may be suspended in an extraordinary situation when",
        "three month time period, does not rise to an extraordinary. situaties under 37 CFR 1.183 to",
        "Accordingly, the request to withdraw under 37 C.F.R. § 1.36(b) is moot.",
        "maximum time period which can be extended under 37 C.F.R. §1.136(a). The effective date of",
        "22-24 under 37 C.F.R. § 41.50(b).",
        "grounds of rejection under 37 C.F.R. § 41.50(b). Dec. 5—8, 35. Inthe",
        "ADMINISTRATIVE PATENT JUDGE UNDER 37 C.F.R. § 41.3 FOR",
        "under 37 CFR § 1.27, like the Fee Transmittal form that was",
        "seq., and disciplinary jurisdiction under 37 C.F.R. § 11.19(a). Patent Owner",
        "disciplinary jurisdiction under 37 C.F.R. § 11.19(a), should Alexander",
        "extension of time under 37 C.F.R. § 1.550(c) to respond to the Decision on",
        "Examiner's grounds of rejection under 37 C.F.R. § 41.50(a). In the petition,",
        # Bare "under" without petition-related word
        "under 35 USC 305.",
    ],
)
def test_false_positives(text: str) -> None:
    """Should NOT return petition_under: rejection under, submission under, etc."""
    assert get_petition_context(text) == ""
