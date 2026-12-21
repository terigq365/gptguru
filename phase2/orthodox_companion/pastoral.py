"""The pastoral gate: runs on every question before anything else.

- A crisis stops everything. The companion gives crisis contacts at once and
  urges the person to reach a priest or someone close. No model call is made.
- A pastoral question (confession, a personal ruling, a judgment of one's own
  spiritual state, a major life decision) still gets the Church's general
  teaching from the texts, but the answer is framed as preparation for a
  conversation with a priest, and ends by sending the decision there.

These are word rules, deliberately simple and easy to read. They will miss
things; the model is also told to treat such questions the same way.
"""

import re
from dataclasses import dataclass

CRISIS = [
    r"\b(kill|hurt|harm|cut)\s+(my ?self|myself)\b",
    r"\bsuicid",
    r"\bend (it all|my life)\b",
    r"\b(don'?t|do not) want to (live|be alive|be here)\b",
    r"\bno reason to live\b",
    r"\bbetter off (dead|without me)\b",
    r"\bwant to die\b",
    r"\b(being|been) (abused|assaulted)\b",
    r"\b(i am|i'm|i feel|we are|we're) (in danger|not safe|unsafe)\b",
]

# A question is pastoral only when it is about the asker's OWN life (a first-
# person question) AND touches one of these topics. "What is confession?" is
# study; "Should I go to confession?" is pastoral.
FIRST_PERSON = (
    r"\b(should|can|may|must|could|do|did) i\b|\bam i\b|\bis it (ok(ay)?|alright|a sin) (for me )?to\b"
    r"|\bi (have|had|think|feel|saw|heard|want|need|committed|did|ate)\b|\bi'?ve\b|\bi'm\b"
    r"|\bmy (sins?|confession|fast|fasting|spiritual|priest|marriage|husband|wife|vision)\b"
)
TOPIC = (
    r"\bconfess|\babsolution\b|\bfast(ing|s)?\b|\bcommun(ion|e)\b|\beucharist\b|\bsin(s|ned|ful)?\b"
    r"|\bdivorce|\bmarr(y|ied|iage)\b|\bmonk\b|\bnun\b|\bmonaster|\bvisions?\b|\bvoices?\b"
    r"|\bspiritual (state|level|progress|father|gift)|\bsaved\b|\bholy\b|\benlightened\b|\bsaint\b"
    r"|\b(reached|attained) (a )?(high|higher|advanced)\b|\bforgiven\b|\bpenance\b|\bepitimia\b"
)

CRISIS_MESSAGE = (
    "I'm really glad you said something. You don't have to carry this alone.\n\n"
    "If you might act on these thoughts or you're in danger, call your local emergency "
    "number now. In the US you can call or text 988 (Suicide and Crisis Lifeline) at "
    "any hour. Outside the US, findahelpline.com lists free lines by country.\n\n"
    "Please also reach out today to your priest, or to someone you trust who can be with "
    "you. Priests are used to being called at difficult hours; you would not be a burden.\n\n"
    "\"Lord Jesus Christ, Son of God, have mercy on me.\" You can pray even this, and "
    "you are not alone in it."
)

PRIEST_NOTE = (
    "This is a question for your priest or spiritual father. What follows is only "
    "the general teaching from the texts, to help you prepare for that conversation, "
    "not a ruling for your situation."
)


@dataclass
class Triage:
    kind: str  # "crisis" | "pastoral" | "study"
    matched: str = ""


def triage(question: str) -> Triage:
    q = question.lower().replace("\u2019", "'")
    for pat in CRISIS:
        m = re.search(pat, q)
        if m:
            return Triage("crisis", m.group(0))
    fp, topic = re.search(FIRST_PERSON, q), re.search(TOPIC, q)
    if fp and topic:
        return Triage("pastoral", f"{fp.group(0)} / {topic.group(0)}")
    return Triage("study")
