"""Transparent rule-based detection of scam warning signs.

The checker works in three deterministic steps.

1. ``normalise_message`` folds case, whitespace, curly quotes, look-alike
   letters, zero-width characters and defanged links into one plain form.
2. ``find_signals`` runs word-boundary regular expressions and link logic over
   the normalised text. A signal is one observable feature, such as "a
   request to move money" or "a link on a domain that imitates Royal Mail".
3. Each ``ScamRule`` names the combination of signals it needs. A rule fires
   only when every group in ``all_of`` has at least one matching signal and no
   signal in ``none_of`` is present. A single stray word never fires a rule.

Every fired rule reports its ``category``, its ``label`` and the matched text,
so the result can always be traced back to the words that caused it.

The rule list is finite. A message that matches nothing has not been shown to
be genuine. It has only failed to match this list.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any

from moneybuffer.scams.explanations import EXPLANATION_TEMPLATES

# ---------------------------------------------------------------------------
# Normalisation
# ---------------------------------------------------------------------------

_INVISIBLE_CHARACTERS = (
    "\u00ad\u034f\u061c\u180e\u200b\u200c\u200d\u200e\u200f"
    "\u202a\u202b\u202c\u202d\u202e\u2060\u2061\u2062\u2063\u2064\ufeff"
)
_PUNCTUATION_FOLDS = {
    "\u2018": "'",
    "\u2019": "'",
    "\u201a": "'",
    "\u201b": "'",
    "\u2032": "'",
    "\u00b4": "'",
    "`": "'",
    "\u201c": '"',
    "\u201d": '"',
    "\u201e": '"',
    "\u00ab": '"',
    "\u00bb": '"',
    "\u2010": "-",
    "\u2011": "-",
    "\u2012": "-",
    "\u2013": "-",
    "\u2014": "-",
    "\u2015": "-",
    "\u2212": "-",
}
# Cyrillic and Greek letters that are routinely swapped in for Latin ones.
_CONFUSABLE_LETTERS = {
    "\u0430": "a",
    "\u0435": "e",
    "\u043e": "o",
    "\u0440": "p",
    "\u0441": "c",
    "\u0445": "x",
    "\u0443": "y",
    "\u0456": "i",
    "\u0455": "s",
    "\u0458": "j",
    "\u04bb": "h",
    "\u0501": "d",
    "\u03bf": "o",
    "\u03b1": "a",
    "\u03b5": "e",
    "\u03b9": "i",
    "\u03ba": "k",
    "\u03bd": "v",
    "\u03c1": "p",
    "\u03c4": "t",
}
_TRANSLATION = str.maketrans(
    {
        **dict.fromkeys(_INVISIBLE_CHARACTERS, None),
        **_PUNCTUATION_FOLDS,
        **_CONFUSABLE_LETTERS,
    }
)
_DEFANGED_SCHEME = re.compile(r"\bhxxp(s?)(?=://)")
_DEFANGED_DOT = re.compile(r"\[\.\]|\(\.\)|\[dot\]|\(dot\)")
_ZERO_FOR_O = re.compile(r"(?<=[a-z])0(?=[a-z])")

_TOP_LEVEL_DOMAINS = (
    "co\\.uk|org\\.uk|gov\\.uk|ac\\.uk|me\\.uk|ltd\\.uk|nhs\\.uk|uk|com|net|org|"
    "info|io|ly|me|app|xyz|top|online|site|club|shop|live|link|click|vip|icu|"
    "cc|ru|cn|co|biz|help|support|page|today|life|world|finance|loans?|win|"
    "work|pro|energy|eu|tv|gl|gd|dev|cloud|tech|store"
)
_LINK_PATTERN = re.compile(
    r"(?:https?://|www\.)[^\s<>\"']+"
    r"|(?<![@\w.-])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+"
    rf"(?:{_TOP_LEVEL_DOMAINS})(?![a-z0-9-])(?:[/?#][^\s<>\"']*)?"
)
_EMAIL_PATTERN = re.compile(r"[a-z0-9._%+-]+@((?:[a-z0-9-]+\.)+[a-z]{2,})")
_LINK_OR_EMAIL = re.compile(f"{_EMAIL_PATTERN.pattern}|{_LINK_PATTERN.pattern}")


def normalise_message(message: str) -> str:
    """Return the plain lower-case form of a message used for matching.

    The steps are: Unicode compatibility folding, removal of accents and
    zero-width characters, straight quotes and hyphens, Latin look-alikes for
    common Cyrillic and Greek letters, re-fanged links (``hxxp`` and
    ``[.]``), a zero used as the letter "o" inside a word, and single spaces.
    """

    text = unicodedata.normalize("NFKD", str(message))
    text = "".join(char for char in text if not unicodedata.combining(char))
    text = text.translate(_TRANSLATION).lower()
    text = _DEFANGED_SCHEME.sub(r"http\1", text)
    text = _DEFANGED_DOT.sub(".", text)
    text = re.sub(r"\s+", " ", text).strip()

    # Undo "acc0unt" style spelling, but leave links and email addresses as
    # written so that a look-alike domain is still reported exactly.
    pieces: list[str] = []
    position = 0
    for match in _LINK_OR_EMAIL.finditer(text):
        pieces.append(_ZERO_FOR_O.sub("o", text[position : match.start()]))
        pieces.append(match.group(0))
        position = match.end()
    pieces.append(_ZERO_FOR_O.sub("o", text[position:]))
    return "".join(pieces)


# ---------------------------------------------------------------------------
# Pattern helpers
# ---------------------------------------------------------------------------

_AMOUNT = (
    r"(?:(?:£|gbp) ?\d[\d,]*(?:\.\d+)?k?"
    r"|\d[\d,]*(?:\.\d+)?k? ?(?:pounds?|quid|gbp))"
)
_GAP_TOKEN = re.compile(r"<(\d)>")


def _compile(pattern: str) -> re.Pattern[str]:
    """Compile a signal pattern.

    ``<n>`` stands for "up to n other words in the same sentence" and
    ``<amt>`` for a sterling amount. The whole pattern is anchored so that it
    cannot begin or end inside another word.
    """

    expanded = pattern.replace("<amt>", _AMOUNT)
    expanded = _GAP_TOKEN.sub(
        lambda m: rf"(?:[^\w.!?]+\w+(?:[.,]\d+)*){{0,{m.group(1)}}}[^\w.!?]+",
        expanded,
    )
    return re.compile(rf"(?<!\w)(?:{expanded})(?!\w)")


# Words that turn "share your code" into "never share your code".
_NEGATION = re.compile(r"(?<!\w)(?:never|not|nobody|no one|wont|dont)(?!\w)|n't(?!\w)")
_CONDITIONAL = re.compile(r"(?<!\w)(?:if|unless|until|failure|failing)(?!\w)")
_CLAUSE_BREAK = re.compile(r"[.!?;:,]| - | but ")


def _is_negated(text: str, start: int) -> bool:
    """Return True when the match at ``start`` sits in a negated clause."""

    window = text[max(0, start - 80) : start]
    clause = _CLAUSE_BREAK.split(window)[-1]
    negation = _NEGATION.search(clause)
    if negation is None:
        return False
    return _CONDITIONAL.search(clause[: negation.start()]) is None


# ---------------------------------------------------------------------------
# Signals
# ---------------------------------------------------------------------------

# Signals whose meaning reverses after "never" or "do not". A genuine passcode
# text that says "never share this code" must not count as a request to share.
NEGATABLE_SIGNALS = frozenset(
    {"code_share_request", "credential_request", "safe_account", "move_money"}
)

_CODE = (
    r"(?:(?:one[- ]time|verification|security|authenti[cs]ation|confirmation|"
    r"login|log-in|activation|access|six[- ]digit|6[- ]digit|four[- ]digit|"
    r"4[- ]digit|sms|text|card[- ]reader|2fa|otp) ?(?:pass)?(?:codes?|"
    r"passwords?|pin|numbers?)|otp|passcodes?|(?:your|my|the|card) pin|"
    r"pin (?:number|code)|pinsentry code)"
)
# A bare "code" counts only when the message says it was sent or received.
_SENT_CODE = (
    r"(?:the |that |your |a )?codes?<6>(?:sent|texted|received|receive|got|"
    r"get|came through|come through|on your phone|by text|by sms|"
    r"from (?:the |your )?bank)"
)
_GIFT_CARD = (
    r"(?:gift ?cards?|gift vouchers?|e-?vouchers?|paysafecards?|"
    r"(?:itunes|google play|steam|amazon|apple|paysafe|xbox|playstation|psn|"
    r"one4all|love2shop|tesco|asda|argos) (?:gift )?(?:cards?|vouchers?|codes?))"
)

SIGNAL_PATTERNS: dict[str, tuple[str, ...]] = {
    # --- Requests for money ------------------------------------------------
    "money_request": (
        r"(?:send|transfer|wire|lend|forward|pay|bank|ping|paypal|revolut)"
        r"(?: me| us| him| her| over| across| it)?<4>"
        r"(?:money|cash|funds|<amt>|payment|the (?:rest|balance|difference|amount))",
        r"(?:can|could|would|will) (?:you|u) (?:please |possibly |just |quickly )?"
        r"(?:cover|lend|loan|spot|sub|pay|transfer|send me|help me (?:out )?"
        r"(?:with|pay))",
        r"(?:i(?:'ll| will)|will|i can) (?:pay|transfer|send) (?:you|u|it) back",
        r"pay (?:you|u) back",
        r"need(?:s|ed)? (?:to borrow|a loan|some money|money|cash|<amt>|"
        r"you to (?:pay|send|transfer|cover))",
        r"(?:send|make|do) (?:a|the|an) (?:bank |urgent |quick |immediate )?"
        r"(?:transfer|payment)",
        r"help (?:me )?(?:out )?(?:with|pay(?:ing)?) (?:the |my |a |some )?"
        r"(?:rent|bills?|fees?|money|cash|costs?|ticket|flight|fare)",
        r"(?:cover|pay for) (?:it|this|that|the (?:flight|ticket|fee|bill|cost))",
        r"need(?:s|ed)? (?:a |an )?(?:bank |quick |urgent )?(?:transfer|payment)",
    ),
    "help_request": (
        r"need(?:s)? (?:your |some |a (?:bit|little) of |urgent )?help",
        r"please help|help me",
    ),
    "payment_demand": (
        r"(?:pay|settle|clear|paying|payment of)<4>(?:fees?|charges?|fine|"
        r"penalty|balance|amount|bill|invoice|debt|arrears|tax|duty|duties|<amt>)",
        r"(?:outstanding|unpaid|overdue|owed|owing|due)<2>(?:amount|balance|"
        r"payment|fees?|charges?|fine|bill|invoice|debt|tax|toll|penalty)",
        r"(?:fees?|charges?|fine|penalty|payment|balance|bill|invoice|tax|toll)"
        r"<3>(?:is|are|remains?|still) (?:outstanding|unpaid|overdue|due|owed|"
        r"required)",
        r"(?:fee|charge|fine|penalty) of <amt>",
        r"(?:small|admin|administration|processing|handling|release|upfront|"
        r"advance|one-off|nominal) (?:fee|charge|payment)",
        r"payment (?:is )?(?:required|needed|now due)",
        r"pay (?:now|today|immediately|here|online|via|at|using)",
        r"settle (?:it|this|now|today|here|up)",
        r"make (?:a|the|your) payment",
    ),
    "bank_transfer_request": (
        r"(?:by|via|through|using|a|direct|straight|make a|do a) "
        r"(?:bank|wire|direct) transfer",
        r"bacs|faster payments?|western union|moneygram",
        r"pay (?:by|via) (?:bank )?transfer",
        r"transfer (?:the |a |your )?(?:deposit|money|funds|payment|balance|<amt>)",
        r"transfer<5>(?:deposit|rent)",
        r"transfer (?:it |the money )?(?:direct|directly|straight)",
        r"sort code",
        r"(?:only |just )?(?:take|takes|accept|accepts) (?:a )?bank transfer",
        r"bank transfer only",
    ),
    "move_money": (
        r"(?:move|transfer|send|shift|put|pay|deposit)(?: all| all of)?<3>"
        r"(?:money|funds|savings|balance|cash)<3>(?:to|into|in)<3>"
        r"(?:account|wallet)",
        r"(?:move|transfer|shift) (?:it|them|everything|your (?:money|funds|"
        r"savings|balance))",
        r"(?:move|transfer|shift|send) (?:the |your |all )?(?:money|funds|"
        r"savings|balance)",
    ),
    # --- Pressure, threats and secrecy -------------------------------------
    "urgency": (
        r"urgent(?:ly)?|immediate(?:ly)?|asap|a\.s\.a\.p|at once",
        r"right (?:away|now)|straight ?away|without delay",
        r"as (?:soon|quickly) as (?:possible|you can)",
        r"(?:do not|don't|dont) delay",
        r"act (?:now|fast|quickly|today)",
        r"(?:call|pay|verify|confirm|claim|respond|reply|click|tap|update|"
        r"unlock|settle|transfer|register|apply|do it|do this|move it|send it) "
        r"(?:right )?now",
        r"within (?:the (?:next )?)?(?:\d+|one|two|three|a few|an) ?"
        r"(?:hours?|hrs?|minutes?|mins?)",
        r"within (?:1|2|3|one|two|three) days?",
        r"within the hour",
        r"in the next (?:\d+ |few )?(?:hours?|minutes|mins)",
        r"today only",
        r"(?:by|before) (?:midnight|the end of (?:the day|today)|close of "
        r"business|tonight|end of day)",
        r"final (?:notice|warning|reminder|attempt|demand|chance|call|"
        r"opportunity)",
        r"last (?:chance|warning|reminder|attempt|notice)",
        r"expir(?:es|ing|e) (?:today|tonight|soon|tomorrow|in \d+)",
        r"time[- ]sensitive|limited time|hurry|deadline",
        r"(?:only|just) \d+ (?:hours?|minutes?|places|spots|slots) "
        r"(?:left|remaining)",
        r"(?:pay|settle|send|transfer|respond|reply|act|call|confirm|verify|"
        r"claim|complete)<4>today",
        r"one more failed attempt",
    ),
    "threat": (
        r"legal (?:action|proceedings|consequences)",
        r"court (?:action|proceedings|summons|order|appearance|hearing|date)",
        r"county court|ccj|warrant|bailiffs?|arrest(?:ed)?|prosecut\w+",
        r"enforcement (?:agents?|action|officers?)",
        r"debt collect\w+",
        r"criminal (?:record|charges?|proceedings|offence|investigation)",
        r"(?:will|may|could|shall|to) (?:be|get) (?:permanently |immediately |"
        r"automatically )?(?:suspended|closed|frozen|terminated|blocked|"
        r"deactivated|locked|restricted|deleted|returned|cancelled|"
        r"disconnected|cut off|disabled|removed|destroyed|reported|referred|"
        r"fined|charged)",
        r"(?:permanent|immediate) (?:suspension|closure|termination|deletion|"
        r"loss)",
        r"lose (?:access|your (?:account|money|funds|savings|number|licen[cs]e|"
        r"parcel|place|benefits?))",
        r"(?:increases?|rises?|doubles?) to <amt>",
        r"(?:further|additional|enforcement) (?:charges|penalties|fines|action)",
        r"(?:points|endorsement) on your licen[cs]e",
        r"licen[cs]e (?:will be |may be )?(?:revoked|suspended|cancelled)",
        r"failure to (?:pay|respond|comply|settle|act|do so|verify|confirm|"
        r"update)",
        r"avoid (?:further |additional |legal |any |enforcement )*(?:action|"
        r"charges|penalties|fines?|suspension|closure|prosecution|"
        r"disconnection)",
        r"returned? to (?:the )?sender",
        r"blacklist\w*",
        r"reported to (?:the )?(?:police|authorities|hmrc|credit \w+)",
    ),
    "secrecy": (
        r"(?:do not|don't|dont|never) (?:tell|mention|say|inform|speak to|"
        r"discuss|talk to|share this with|let)<4>(?:anyone|anybody|family|mum|"
        r"dad|parents?|husband|wife|partner|friends?|colleagues?|staff|branch|"
        r"bank|police|children|kids|know)",
        r"keep (?:this|it|things) (?:private|secret|quiet|confidential|"
        r"between (?:us|ourselves)|to yourself|just between)",
        r"(?:just )?between (?:us|you and me|ourselves)",
        r"tell (?:no ?one|nobody)",
        r"in (?:strict )?confidence",
        r"our (?:little )?secret",
    ),
    "bank_secrecy": (
        r"(?:do not|don't|dont|never) (?:tell|inform|trust|speak to|talk to|"
        r"mention (?:this|it|anything) to|say anything to|alert|involve) "
        r"(?:the |your )?(?:bank|branch|bank staff|cashier|teller)",
        r"if (?:the |your )?(?:bank|branch|cashier|staff|they)<3>"
        r"(?:asks?|calls?|questions?|queries|query)",
        r"(?:bank |branch )?staff (?:may|might|could|are)<3>involved",
        r"lie to (?:the |your )?bank",
        r"ignore (?:the |any |your bank's )?(?:scam |fraud )?warnings?",
    ),
    "callback_request": (
        r"(?:call|ring|phone|telephone|text|contact|whatsapp|message|dm|email) "
        r"(?:us|me|back|our \w+|the (?:number|team|office|agent|helpline|"
        r"hotline)|this number|now|immediately|on|at|0\d+|agent|mr|mrs|ms|dr)",
        r"reply (?:yes|y|stop|now|with|to this|asap|urgently|immediately|here)",
        r"(?:text|message) (?:me )?back",
        r"press \d",
        r"speak to (?:an?|our) (?:agent|advisor|adviser|officer|"
        r"representative|operator)",
        r"respond (?:to this|now|immediately|within)",
    ),
    "phone_number": (r"(?:\+44 ?|0)\d(?:[ -]?\d){8,10}",),
    "messaging_app": (r"telegram|whatsapp|signal app|wechat|snapchat|google chat",),
    "link_reference": (
        r"(?:click|tap|press|follow|use|visit|open|via|through|using|at|on) "
        r"(?:on )?(?:the|this|our|your|a) (?:secure |following |official |"
        r"attached |unique |personal |login |payment |verification )*"
        r"(?:link|url|button|form)",
        r"(?:tinyurl|bit\.?ly|short|shortened) link",
        r"link (?:below|above|here|attached|provided|in this)",
        r"(?:click|tap) (?:here|below|now)",
        r"(?:settle|pay|complete|verify|confirm|claim|update|reschedule|rebook|"
        r"track|unlock|register|apply)(?: it| this| that| now| yours)? here",
        r"complete the form|fill (?:in|out) (?:the|this|our) form",
        r"log ?in (?:here|below|now|to (?:confirm|verify|update|secure|avoid))",
        r"scan (?:the|this) qr(?: code)?",
    ),
    # --- People and organisations ------------------------------------------
    "family_address": (
        r"(?:hi|hey|hello|hiya|morning|evening) ?,? ?(?:mum|mam|mom|mummy|dad|"
        r"daddy|nan|nana|nanny|gran|grandma|grandad|granny|grandpa|auntie|"
        r"aunty|uncle)",
        r"(?:mum|mam|mom|mummy|dad|daddy|nan|gran|grandma|grandad) ?,? "
        r"(?:it(?:'s| is) me|its me|i(?:'ve| have)|i|my|can|could|are)",
        r"it(?:'s| is|s) (?:me|your (?:son|daughter|grandson|granddaughter|"
        r"child|kid|boy|girl|brother|sister|nephew|niece))",
        r"guess who",
    ),
    "new_number": (
        r"(?:new|temporary|temp|different|other|spare|replacement) (?:number|"
        r"sim|contact number|phone number|mobile number)",
        r"(?:temporary|temp|spare|borrowed|replacement) (?:phone|mobile)",
        r"(?:number|phone) (?:has |is )?(?:changed|new)",
        r"changed (?:my )?(?:number|phone|mobile)",
        r"(?:lost|broke|broken|dropped|smashed|cracked|damaged|drowned) "
        r"(?:my |the )?(?:old )?(?:phone|mobile|iphone|samsung|screen)",
        r"(?:my |the )?(?:phone|mobile|iphone)<3>(?:broke|broken|smashed|died|"
        r"dead|damaged|lost|stolen|cracked|toilet|loo|sink|water damaged?|"
        r"not working|bust|packed (?:in|up))",
        r"(?:delete|ignore|bin|remove) (?:my |the )?old (?:number|one|contact)",
        r"(?:text|message|whatsapp|contact|reach) me on (?:this|here|my new)",
        r"(?:using|borrowing|on) (?:a |my )?(?:friend|mate|colleague|flatmate)"
        r"(?:'s|s)? (?:phone|mobile|number)",
        r"save (?:this|my new) number",
    ),
    "busy_pretext": (
        r"(?:stuck|tied up|busy) in (?:a |an )?(?:meeting|conference|call)",
        r"(?:can't|cannot|cant|unable to) (?:talk|call|speak|take calls|"
        r"take a call)",
        r"(?:will|i'll) explain (?:later|everything|when)",
        r"(?:will|i'll) reimburse you",
        r"are you (?:free|available|at your desk)",
        r"need a (?:quick |small |big )?favou?r",
    ),
    "bank_generic": (
        r"(?:your|the|my) (?:bank|building society|card provider|card issuer)"
        r"(?:'s)?",
        r"online banking|bank account|bank alert|bank security",
        r"bank (?:warning|notice|notification)",
    ),
    "fraud_team": (
        r"(?:fraud|security|scam) (?:team|department|dept|prevention|unit|"
        r"squad|line|desk|centre|center|office|investigations?)",
        r"fraud (?:alert|check)",
        r"(?:lloyds|natwest|barclays|hsbc|santander|halifax|nationwide|monzo|"
        r"starling|tsb|bank|banking|card|customer|account) security",
    ),
    "org_police": (
        r"police|action fraud|national crime agency|nca|detective|"
        r"(?:dc|pc|ds|di|sgt|sergeant|constable|inspector|officer) [a-z]+|"
        r"fraud squad|scotland yard|interpol|cid",
    ),
    "official_generic": (
        r"tax (?:office|refund|rebate|return|code|credit|bill)",
        r"self[- ]assessment|national insurance|ni number|universal credit",
        r"(?:the |your |local |city |county |borough |district )?council(?: tax)?",
        r"government(?: gateway)?|gov\.uk|hm (?:courts|government)",
        r"cost[- ]of[- ]living (?:payment|support|grant|help)",
        r"energy (?:bills? )?(?:support|rebate|discount|grant|refund|scheme)",
        r"winter fuel (?:payment|allowance)|warm home discount",
        r"household support fund|benefits? (?:office|payment|claim)",
        r"vehicle tax|road tax|car tax|driving licen[cs]e",
        r"tv licen[cs]e",
    ),
    # --- Accounts, codes and credentials -----------------------------------
    "safe_account": (
        r"(?:safe|secure|holding|protected|safeguard(?:ing|ed)?|quarantine)"
        r"(?: \w+)? account",
        r"(?:temporary|new|different|separate|another|designated) "
        r"(?:holding |secure |safe |protected )?account"
        r"<4>(?:while|until|whilst|to protect|to keep|for protection)",
        r"account (?:we have|we've|i have|i've|has been) (?:set up|opened|"
        r"created) (?:for you|in your name)",
    ),
    "protect_pretext": (
        r"(?:to )?(?:keep|protect|secure|safeguard) (?:your |the )?(?:money|"
        r"funds|savings|balance)(?: safe| secure)?",
        r"while we (?:investigate|look into|secure|block)",
    ),
    "account_compromised": (
        r"(?:account|card|online banking|details|device|identity|profile|"
        r"password)<3>(?:compromised|hacked|breached|at risk|under attack|"
        r"cloned|targeted|stolen)",
        r"(?:suspicious|unusual|fraudulent|unauthori[sz]ed|unrecogni[sz]ed|"
        r"irregular) (?:bank )?(?:activity|transactions?|payments?|logins?|"
        r"log-ins?|sign-ins?|attempts?|transfers?|direct debits?|purchases?|"
        r"access|devices?)",
        r"(?:payment|transaction|login|log-in|sign-in)<5>(?:looks?|seems?|"
        r"appears?) (?:unusual|suspicious|fraudulent|out of character)",
        r"new (?:payee|device|login|log-in|sign-in)<3>(?:added|set up|detected|"
        r"registered|requested|attempted)",
        r"(?:a |an )?(?:new|unknown|unrecogni[sz]ed) (?:payee|device)",
        r"someone (?:has |is )?(?:tried|trying|attempted|attempting|accessed) "
        r"(?:to )?(?:access|log ?in|use|your)",
        r"(?:been|was|were) (?:hacked|compromised|breached)",
    ),
    "account_problem": (
        r"(?:account|card|access|online banking|profile|subscription|"
        r"membership|service|apple id|licen[cs]e|payment method|wallet|"
        r"number|sim)<4>(?:suspended|locked|frozen|paused|restricted|limited|"
        r"disabled|blocked|on hold|deactivated|closed|terminated|expired|"
        r"expires?|expiring|closure|suspension)",
        r"(?:suspended|locked|frozen|paused|restricted|limited|disabled|"
        r"blocked|deactivated|closed) your (?:account|card|access|service|"
        r"profile|online banking)",
        r"needs? (?:urgent |immediate |to be )?(?:verification|verifying|"
        r"verified|updating|updated|confirmation|confirmed|re-?activation|"
        r"reactivated|validating|validated)",
        r"(?:verify|confirm|validate|re-?activate|unlock|restore|update|"
        r"secure|unfreeze|reinstate) (?:your|the) (?:bank |online |banking )?"
        r"(?:account|identity|card|"
        r"details|information|payment|billing|profile|access|device|"
        r"subscription|membership)",
        r"(?:urgent|immediate|security) verification(?: required| needed)?",
        r"verification (?:is )?(?:required|needed)",
        r"payment (?:has |was |method )?(?:failed|declined|been declined|"
        r"could not be (?:processed|taken)|unsuccessful)",
        r"(?:billing|payment) (?:problem|issue|error|failure)",
        r"unable to (?:process|take|collect) your (?:payment|direct debit)",
        r"(?:storage|mailbox|inbox) is (?:full|almost full)",
        r"(?:avoid|prevent) (?:closure|suspension|deactivation|cancellation)",
        r"(?:has|have) been (?:temporarily |permanently )?(?:suspended|locked|"
        r"frozen|restricted|limited|deactivated|disabled)",
    ),
    "code_share_request": (
        r"(?:share|give|tell|send|forward|read(?: out| back)?|provide|confirm|"
        r"pass|quote|screenshot|text|message|repeat|relay)"
        rf"(?: me| us| them| it| over| on| back)?<4>{_CODE}",
        r"(?:share|give|tell|send|forward|read(?: out| back)?|provide|confirm|"
        rf"pass|quote|screenshot|text|message|repeat|relay)(?: me| us)? {_SENT_CODE}",
        rf"{_CODE}<5>(?:send|forward|read|text|pass|give|tell|share|message) "
        r"(?:it|that|them)(?: back| on| over)? (?:to|with) (?:me|us|them|the)",
        rf"what(?:'s| is|s) the {_CODE}",
        r"codes?<8>(?:send|forward|text|pass|give|tell|read|message) "
        r"(?:it|that|them)(?: back| on| over)? (?:to|with) (?:me|us)",
        r"(?:a |the )?codes?<6>(?:by mistake|by accident|in error|accidentally)",
        rf"(?:need|want|require|ask for) (?:you to (?:send|give|tell|read)|"
        rf"the|that|your) {_CODE}",
    ),
    "credential_request": (
        r"(?:confirm|verify|update|provide|enter|re-enter|reenter|submit|"
        r"supply|give|send|validate|share|input|type in|key in|fill in)<5>"
        r"(?:(?:login|log-in|log in|sign-in|security|bank(?:ing)?|card|"
        r"account|personal|payment|billing|your|full) (?:details|credentials|"
        r"information|info)|passwords?|passcodes?|pin|sort code|account "
        r"number|card number|cvv|security (?:code|number|answers?)|memorable "
        r"(?:word|information)|maiden name|national insurance number|"
        r"ni number|long card number)",
    ),
    "trusted_route": (
        r"(?:number|details) on the back of your card",
        r"(?:in|via|using|open|through|check) (?:the|your|our) (?:official |"
        r"mobile |banking )?app",
        r"(?:we(?:'ll| will)|will) never ask",
        r"never share|do not share|don't share",
        r"no (?:further )?action (?:is )?(?:needed|required)",
        r"(?:do not|don't) need to do anything",
    ),
    # --- Refunds, fines and fees -------------------------------------------
    "refund_offer": (
        r"(?:eligible|entitled|qualif(?:y|ied|ies)|owed|due|pending|awaiting|"
        r"approved|unclaimed|outstanding|calculated|issued|receive|claim|"
        r"process)<7>(?:refund|rebate|repayment|overpayment|reimbursement|"
        r"compensation|grant|discount|cost[- ]of[- ]living payment|support "
        r"payment)",
        r"(?:refund|rebate|repayment|overpayment|reimbursement|compensation|"
        r"grant|cost[- ]of[- ]living payment|support payment)<5>(?:of <amt>|"
        r"ready|waiting|pending|due|available|owed|approved|calculated|issued|"
        r"authorised|claim|unclaimed|expires?)",
        r"(?:hmrc|tax|council tax|energy|tv licen[cs]e|dvla) (?:refund|rebate)",
        r"claim (?:your|the|a|it) (?:refund|rebate|payment|money|grant|"
        r"discount|compensation)",
    ),
    "claim_step": (
        r"claim (?:your|it|now|here|the|within|by|yours|today)",
        r"to (?:claim|receive|redeem|release) (?:your|the|it|this)",
        r"unclaimed",
    ),
    "upfront_fee": (
        r"(?:upfront|up-front|advance|admin|administration|processing|"
        r"arrangement|insurance|broker(?:'s)?|release|security|legal|transfer|"
        r"verification|clearance|registration|activation|handling|delivery|"
        r"courier|onboarding|refundable) (?:fee|payment|deposit|charge|"
        r"premium)",
        r"(?:fee|payment|deposit|charge)<5>(?:before|to release|to receive|"
        r"is required|upfront|in advance|first)",
        r"pay<4>(?:first|upfront|in advance|before (?:we|you|the|it))",
        r"first (?:instal+ment|repayment|month(?:'s)? payment) (?:upfront|"
        r"in advance|first|now)",
    ),
    "delivery_problem": (
        r"(?:could ?not|couldn't|couldnt|unable to|failed to|tried to|"
        r"attempted to|were not able to|weren't able to)<3>(?:deliver|"
        r"delivery|be delivered)",
        r"(?:missed|failed|attempted|unsuccessful) (?:a |your |the )?"
        r"(?:delivery|attempt)",
        r"attempted (?:delivery|to deliver)",
        r"(?:delivery|redelivery) (?:has |attempt )?(?:failed|was unsuccessful|"
        r"unsuccessful)",
        r"(?:parcel|package|shipment|item|delivery|order|consignment)<3>"
        r"(?:held|on hold|waiting|pending|stuck|delayed|returned|undelivered|"
        r"suspended|detained|stopped|undeliverable)",
        r"incomplete (?:address|delivery (?:address|information|details))",
        r"(?:held|stuck) (?:at|in) (?:customs|the depot|our depot|"
        r"our warehouse)",
        r"(?:reschedule|rearrange|rebook) (?:your |the |a )?(?:delivery|"
        r"redelivery)",
    ),
    "delivery_fee_request": (
        r"(?:pay|settle|payment of|requires?|outstanding|unpaid|owed|due)<5>"
        r"(?:re-?delivery|shipping|customs|postage|delivery|handling|import|"
        r"clearance|release|storage|rescheduling)<2>(?:fees?|charges?|costs?|"
        r"payment|duty|duties)",
        r"(?:unpaid|outstanding) (?:customs|shipping|postage|import|delivery|"
        r"re-?delivery)<2>(?:fees?|charges?|costs?|duty|duties)",
        r"(?:re-?delivery|shipping|customs|postage|delivery|handling|import|"
        r"clearance|release|storage)<2>(?:fees?|charges?|duty|duties)"
        r"(?:<4>(?:unpaid|outstanding|required|due|must be paid|<amt>))",
        r"(?:re-?delivery|delivery|parcel|package|shipment)<3>(?:requires?|"
        r"needs?)<3>(?:small |a )?payment",
        r"(?:pay|settle)<4>(?:to|and) (?:reschedule|redeliver|release|keep|"
        r"receive) (?:it|your|the)",
        r"held until (?:you|payment)<3>(?:pay|fee|received)",
        r"(?:needs?|requires?|awaiting|pending)<2>(?:payment|fee)<5>"
        r"(?:re-?delivery|delivery|parcel|customs|postage|shipping)",
    ),
    "parcel_context": (
        r"parcels?|packages?|shipments?|consignments?|courier|"
        r"your (?:delivery|order|item)|redelivery|missed delivery",
    ),
    "pcn_context": (
        r"penalty charge(?: notice)?|pcn|fixed penalty(?: notice)?|fpn",
        r"parking (?:fine|charge|ticket|penalty|notice|invoice|violation|"
        r"contravention|enforcement)",
        r"(?:unpaid|outstanding|overdue) (?:toll|parking|congestion|ulez|"
        r"road|crossing)(?: \w+)?",
        r"toll (?:charge|fee|payment|road|crossing|invoice)",
        r"dart charge|congestion charge|ulez|clean air zone",
        r"speeding (?:fine|ticket|penalty)",
        r"traffic (?:fine|penalty|offence|violation)",
        r"notice to (?:owner|keeper)",
    ),
    # --- Investment, crypto and romance ------------------------------------
    "investment_context": (
        r"invest(?:ment|ments|ing|or|ors|ed)?|crypto(?:currency)?|bitcoin|btc|"
        r"ethereum|usdt|forex|trading|traders?|broker(?:'s)?|portfolio|stocks?|"
        r"shares|fund|profits?|returns?|roi|yield|dividends?|algorithm|"
        r"signals|mining|nfts?|tokens?|coins?|wallet|pension|isa",
    ),
    "guaranteed_returns": (
        r"guarantee[ds]?<3>(?:returns?|profits?|income|earnings|payouts?|roi|"
        r"yield|interest|gains?)",
        r"(?:returns?|profits?)<2>guaranteed",
        r"risk[- ]free|no risk|zero risk|without (?:any )?risk",
        r"(?:can't|cannot|can not|cant) lose|no way to lose",
        r"(?:completely|totally|100%|perfectly|absolutely) safe",
        r"double (?:your|my|the) (?:money|investment|deposit|bitcoin|crypto|"
        r"savings)",
        r"(?:doubled|tripled) (?:my|their|his|her) (?:money|investment|"
        r"savings)",
        r"\d{2,4} ?%<2>(?:a|per|each|every) (?:day|week|month)",
        r"\d{2,4} ?% (?:returns?|profits?|roi|gains?|growth)",
        r"(?:returns?|profits?|roi|gains?) of (?:up to )?\d{2,4} ?%",
        r"(?:returning|earning|making|paying) \d{2,4} ?%",
        r"(?:daily|weekly) (?:returns?|profits?|payouts?|income|earnings)",
        r"(?:turn(?:ed)?|grow|grew|made|make) <amt> (?:in|into|to|from)",
        r"passive income|financial freedom|get rich|make a fortune",
        r"(?:made|making|earned|earning) (?:me |us |him |her )?(?:so much|"
        r"a lot of|loads of|a fortune|thousands)",
        r"insider (?:tip|info|information|knowledge)",
    ),
    "invest_call_to_action": (
        r"(?:minimum|start with|starting from|only|just need|deposit|invest|"
        r"top up) <amt>",
        r"open (?:your|an) account",
        r"(?:i(?:'ll| will| can)|let me) (?:show|teach|guide|help) (?:you|u)",
        r"(?:join|sign up|get started|dm me|message me|add me)",
        r"limited (?:spots|places|slots)",
    ),
    "withdrawal_fee": (
        r"(?:fee|tax|charge|deposit|payment|commission|verification)<6>"
        r"(?:before|to|in order to|so)<4>(?:withdraw(?:al)?|release|unlock|"
        r"cash out|access|unfreeze|process)",
        r"(?:withdraw(?:al)?|release|unlock|cash out|unfreeze)<4>(?:fee|tax|"
        r"charge|deposit)",
        r"tax to release",
        r"pay<4>to (?:release|unlock|withdraw|unfreeze)",
    ),
    "winnings_context": (
        r"profits?|funds|winnings|balance|wallet|earnings|commission|payout|"
        r"prize|inheritance|compensation",
    ),
    "trading_mentor": (
        r"(?:my|an?|our) (?:mentor|uncle|aunt|friend|cousin|teacher|analyst|"
        r"contact|professor|coach)<6>(?:trading|crypto|invest\w*|platform|"
        r"signals|broker|insider)",
        r"(?:trading|investment|crypto) (?:platform|app|site|group|mentor|"
        r"teacher|coach|signals|account)",
        r"teach (?:you|u) (?:how )?to (?:trade|invest)",
        r"i can (?:show|teach|guide) (?:you|u)",
    ),
    "romance_affection": (
        r"my (?:love|darling|dear|dearest|sweetheart|angel|queen|king|honey|"
        r"baby|babe|soulmate)",
        r"i love you|love you so much|i(?:'m| am) falling for you",
        r"(?:can't|cannot|cant) wait to (?:meet|see|be with|hold) you",
        r"come (?:and )?(?:see|visit|meet|be with) you",
        r"we can (?:finally )?(?:be together|meet)",
        r"our future|thinking (?:of|about) you|miss you",
        r"since we (?:met|matched|started (?:talking|chatting))",
        r"dating (?:site|app)|tinder|bumble|hinge",
        r"(?:hi|hey|hello|morning|goodnight|good morning) (?:beautiful|"
        r"handsome|gorgeous|dear|dearest|honey|darling|sweetie|babe|my love)",
        r"darling|sweetheart|sweetie|honey",
    ),
    "hardship": (
        r"(?:stuck|stranded|detained|trapped) (?:at|in|on|abroad|overseas|"
        r"here)",
        r"my (?:card|account|bank|wallet|funds|money)<4>(?:frozen|froze|"
        r"blocked|declined|locked|stopped working|restricted|on hold)",
        r"(?:froze|blocked|locked|declined|frozen) my (?:card|account)",
        r"(?:can't|cannot|cant|unable to) access my (?:money|account|funds|"
        r"bank|savings)",
        r"(?:hospital|medical|surgery|doctor|treatment) (?:bills?|fees|costs)",
        r"(?:customs|visa|lawyer|legal|inheritance) (?:fees?|costs?|tax|"
        r"charges?)",
        r"travel documents|oil rig|peacekeeping|military base",
        r"inheritance|savings released",
        r"release (?:of )?my (?:funds|savings|inheritance|money)",
        r"(?:money|funds) for (?:travel|my flight|the flight|a ticket)",
        r"(?:holding|held|seized|confiscated|impounded)<4>(?:luggage|bags?|"
        r"passport|parcel|goods|belongings|gold|package)",
        r"customs (?:office|officers?|officials?)",
    ),
    # --- Tech support ------------------------------------------------------
    "remote_access_request": (
        r"(?:download|install|open|run|launch|get|use|load|start)<5>"
        r"(?:anydesk|any desk|teamviewer|team viewer|quick ?assist|"
        r"ultraviewer|logmein|rustdesk|screenconnect|remote (?:access|desktop|"
        r"support) (?:app|software|tool|program))",
        r"(?:anydesk|teamviewer|team viewer|ultraviewer|rustdesk)<5>"
        r"(?:download|install|open|code|id|number|so (?:we|i)|to (?:fix|"
        r"connect|secure|refund|remove|check))",
        r"(?:grant|give|allow)<4>(?:remote )?access to your (?:computer|"
        r"device|pc|laptop|phone|screen|machine)",
        r"remote (?:access|session|control) (?:to|of|on) your",
        r"share your screen|screen[- ]shar(?:e|ing)",
        r"let (?:me|us|our (?:technician|engineer|agent)) (?:connect|access|"
        r"in|take control)",
    ),
    "tech_problem": (
        r"virus(?:es)?|malware|trojan|spyware|ransomware|infected",
        r"hackers?|been hacked",
        r"security (?:alert|warning|breach)",
        r"error code",
        r"(?:suspicious|unusual|illegal) activity on your (?:computer|device|"
        r"pc|network|ip|ip address|router|internet|line)",
        r"(?:computer|device|pc|laptop|router|ip address|internet|broadband|"
        r"line)<4>(?:compromised|at risk|infected|hacked|disconnected|"
        r"cut off|blocked)",
    ),
    "tech_org": (
        r"(?:technical|tech|customer|it) support",
        r"technicians?|engineers?|support (?:team|desk|agent)|helpdesk|"
        r"help desk",
        r"windows|openreach|talktalk|norton|mcafee|geek squad",
    ),
    # --- Buying, selling and renting ---------------------------------------
    "marketplace_context": (
        r"ebay|vinted|gumtree|marketplace|depop|shpock|preloved|autotrader",
        r"(?:your|the|this|my) (?:listing|advert|ad|item)",
        r"is (?:this|it) still available|for sale",
        r"sellers?|buyers?",
        r"i(?:'m| am) interested in (?:the|your|buying)",
    ),
    "ticket_context": (r"(?:e-?)?tickets?",),
    "rental_context": (
        r"flat|room|property|apartment|studio|bedsit|rental|tenancy|landlord|"
        r"letting|viewings?|holiday (?:let|cottage|home)|caravan|villa|"
        r"lodge|to rent|for rent|rent",
    ),
    "ff_payment": (r"friends (?:and|&|n|\+) family|family (?:and|&) friends|f&f|fnf",),
    "pay_word": (r"paypal|pay|paying|paid|payment|fees?|deposit",),
    "off_platform": (
        r"(?:outside|off|away from|not through|without using|bypass(?:ing)?|"
        r"avoid(?:ing)?) (?:of )?(?:the )?(?:app|platform|site|website|ebay|"
        r"vinted|gumtree|facebook|marketplace|paypal|airbnb|system)",
        r"(?:avoid|save on|skip|dodge|no) (?:the |platform |seller |paypal |"
        r"ebay |booking |service |selling )?fees",
        r"(?:chat|talk|deal|speak|continue|sort (?:it|this)) (?:off|outside|"
        r"away from) (?:the )?(?:app|platform|site)",
        r"transfer (?:direct|directly|straight)",
    ),
    "move_chat": (
        r"(?:whatsapp|telegram|text|email) me (?:on|at|instead|directly)",
        r"message me on (?:whatsapp|telegram)",
        r"send me your (?:number|email|mobile|phone number)",
        r"(?:my |a |the )?(?:courier|driver|shipping agent) (?:will|to) "
        r"(?:collect|pick)",
        r"(?:send|arrange|book|organise) (?:a|my|the) (?:courier|driver|"
        r"shipping agent)",
    ),
    "deposit_upfront": (
        r"(?:deposit|holding (?:fee|deposit)|reservation fee|first month(?:'s)?"
        r" rent|payment|money)<6>(?:to (?:secure|hold|reserve)|before "
        r"(?:the |a |any )?(?:viewing|you (?:view|see|collect)|i (?:can )?"
        r"(?:send|post|ship|release|hold)))",
        r"(?:secure|hold|reserve) (?:it|the (?:flat|room|property|item|"
        r"tickets?|car|puppy|booking))<6>(?:deposit|payment|transfer|pay)",
        r"(?:pay|send|transfer)<4>(?:deposit|upfront|in advance)",
        r"(?:deposit|payment|full amount|money) (?:upfront|in advance|first)",
        r"(?:can't|cannot|cant|unable to|no) (?:do |offer |arrange )?viewings?",
        r"(?:i'm|i am|currently) (?:abroad|overseas|out of the country|"
        r"working away)",
        r"lots of (?:interest|people interested)",
    ),
    # --- Jobs --------------------------------------------------------------
    "job_context": (
        r"jobs?|recruit(?:er|ers|ment|ing)|hiring|vacanc(?:y|ies)|position|"
        r"role|work(?:ing)? from home|remote work|part[- ]time|full[- ]time|"
        r"side (?:hustle|income)|employment|hr (?:team|department|manager)|"
        r"your (?:cv|resume)|programme|for a living|extra income",
    ),
    "easy_pay": (
        r"<amt> ?(?:-|to) ?<amt> ?(?:a|per|/|each) ?(?:day|hour|hr|week)",
        r"<amt> ?(?:a|per|/|each) ?(?:day|hour|hr|week)",
        r"earn (?:up to|extra|money|cash|<amt>)",
        r"(?:daily|weekly) (?:pay|wages?|salary|payments?|commission)",
        r"paid (?:daily|same day|instantly|every day)",
        r"(?:earn|unlock|high|your|withdraw|\d+ ?%|<amt>) commission",
    ),
    "low_effort": (
        r"no experience(?: is)? (?:needed|required|necessary)",
        r"(?:only|just) \d+(?: ?- ?\d+)? ?(?:minutes|mins|hours|hrs) (?:a|per) "
        r"day",
        r"from (?:your|the comfort of your) (?:phone|home|mobile|sofa)",
        r"flexible hours|no interview|in your spare time",
    ),
    "task_work": (
        r"(?:simple|easy|online|daily) tasks?|task (?:orders?|job)",
        r"(?:rate|review|like|boost|optimi[sz]e|rating|reviewing|liking)<3>"
        r"(?:hotels?|products?|apps?|videos?|listings?|orders?|items?|songs?|"
        r"posts?|merchants?)",
        r"data[- ]entry|first batch|app optimi[sz]ation",
        r"(?:complete|completing) (?:orders|sets|tasks)",
        r"tasks? (?:account|platform|app)",
    ),
    "unsolicited_recruit": (
        r"you(?:'ve| have) been (?:selected|shortlisted|chosen)",
        r"(?:we|i) (?:found|came across|received|got) your (?:cv|resume|"
        r"profile|number|details)",
        r"are you (?:still )?(?:looking for|interested in) (?:a |an )?(?:job|"
        r"work|role|extra income|part[- ]time)",
    ),
    "job_fee": (
        r"(?:onboarding|training|registration|starter|activation|admin|"
        r"background check|dbs|equipment|uniform|processing|security|"
        r"refundable) (?:fee|deposit|cost|kit|payment)",
        r"pay (?:a |an |the )?(?:\w+ )?(?:deposit|fee)",
        r"(?:deposit|top[- ]?up|recharge|pay)<5>to (?:unlock|activate|start|"
        r"continue|withdraw|release|access)",
        r"unlock (?:your )?(?:commission|earnings|tasks|account|portal)",
        r"deposit required",
    ),
    # --- Loans and prizes --------------------------------------------------
    "loan_offer": (
        r"(?:loan|credit|finance)<5>(?:approved|pre-?approved|guaranteed|"
        r"accepted|ready|available|agreed)",
        r"(?:approved|pre-?approved|guaranteed|eligible|qualif(?:y|ied)|"
        r"accepted)<5>(?:loan|credit|finance)",
        r"loan of <amt>|borrow (?:up to )?<amt>",
    ),
    "loan_easy": (
        r"no credit checks?",
        r"bad credit (?:ok|welcome|accepted|no problem)",
        r"regardless of (?:your )?credit",
        r"guaranteed (?:loan|approval|acceptance)",
        r"instant (?:loan|decision|approval)",
    ),
    "won_claim": (
        r"(?:you(?:'ve| have)|you|your (?:number|mobile|email|name|ticket)) "
        r"(?:\w+ ){0,2}(?:won|been (?:randomly )?(?:selected|chosen|drawn|"
        r"picked))",
        r"congrat(?:s|ulations)",
        r"(?:lucky )?winner|winning (?:number|ticket|entry)",
    ),
    "prize_term": (
        r"prizes?|jackpot|lottery|lotto|sweepstakes?|raffle|prize draw|"
        r"giveaway|euromillions|postcode lottery|rewards?|winnings",
        r"free (?:iphone|gift|voucher|gift card|holiday|tv)",
        r"won <amt>",
    ),
    # --- Payment methods ---------------------------------------------------
    "gift_card": (_GIFT_CARD,),
    "send_codes": (
        r"(?:send|text|email|give|read|forward|whatsapp|message) (?:me|us|over|"
        r"back)<4>(?:codes?|numbers?|pins?|photos?|pictures?|pics?)",
        r"(?:codes?|numbers?|pins?|photos?|pictures?)<4>(?:to me|to us)",
        r"scratch<4>(?:back|panel|off)",
    ),
    "cash_handover": (
        r"(?:courier|driver|colleague|someone|agent) will (?:collect|come|"
        r"pick|attend|call round)",
        r"hand<3>(?:card|cash|money|pin)<3>(?:to|over)",
        r"hand (?:over|it over|them over)",
        r"withdraw<4>(?:cash|money|<amt>)",
        r"as evidence|under investigation|undercover",
        r"counterfeit (?:notes|cash|money)",
    ),
    "gift_card_as_payment": (
        rf"(?:pay|paid|payment|settle|settled|paying)<6>{_GIFT_CARD}",
        rf"{_GIFT_CARD}<4>(?:to pay|as payment|to settle|to clear)",
    ),
    "gift_card_buy": (
        rf"(?:buy|purchase|grab|get|pick up|picking up|need)<6>{_GIFT_CARD}",
    ),
    "crypto_atm": (
        r"(?:bitcoin|crypto|btc) (?:atm|machine|kiosk)s?",
        r"(?:atm|machine|kiosk)<4>(?:bitcoin|crypto)",
        r"qr code<6>(?:deposit|pay|send|bitcoin|crypto)",
    ),
    "crypto_payment": (
        r"(?:deposit|pay|send|convert|transfer|settle)<6>(?:in|into|to|via|"
        r"using|by|as|with) (?:bitcoin|crypto|cryptocurrency|btc|usdt|"
        r"ethereum)",
        r"(?:send|buy|deposit|add) (?:the |some |more )?(?:bitcoin|btc|crypto|"
        r"usdt)",
        r"wallet address",
    ),
    # --- Invoices ----------------------------------------------------------
    "bank_details_change": (
        r"(?:new|updated|changed|revised|amended) (?:bank(?:ing)?|account|"
        r"payment|remittance) (?:details|information|provider)",
        r"(?:our|my|the company's|supplier) (?:bank(?:ing)?|payment )?"
        r"(?:account|details|bank details)<2>(?:changed|updated|moved|"
        r"switched|amended)",
        r"(?:changed|updated|switched|moved|amended) (?:our|my|the) "
        r"(?:bank(?:ing)?|account|payment)",
        r"pay (?:this|the new|our new|the following|into this) "
        r"(?:bank )?account",
        r"changed account",
        r"(?:this|the) (?:new|changed) (?:bank )?account",
        r"ignore (?:the |our )?(?:old|previous) (?:bank |account |invoice )?"
        r"details",
        r"use the (?:sort code|account|details)<5>(?:below|instead|from now|"
        r"going forward)",
        r"update the payee",
        r"(?:our|my) bank (?:has |have )?(?:changed|moved|switched)",
        r"(?:new|updated|different) (?:sort code|account number|iban)",
    ),
    "invoice_context": (
        r"invoices?|suppliers?|payee|remittance|outstanding|balance|payments?|"
        r"pay|paid",
    ),
}

_COMPILED_SIGNALS: dict[str, tuple[re.Pattern[str], ...]] = {
    key: tuple(_compile(pattern) for pattern in patterns)
    for key, patterns in SIGNAL_PATTERNS.items()
}


# ---------------------------------------------------------------------------
# Organisations and links
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Organisation:
    """A named organisation, the domains it really uses, and how to spot fakes."""

    key: str
    sector: str
    names: tuple[str, ...]
    domains: tuple[str, ...]
    host_parts: tuple[str, ...] = ()
    host_substrings: tuple[str, ...] = ()


ORGANISATIONS: tuple[Organisation, ...] = (
    # Delivery
    Organisation(
        "royal_mail",
        "delivery",
        (r"royal ?mail",),
        ("royalmail.com", "parcelforce.com"),
        host_substrings=("royalmail",),
    ),
    Organisation(
        "parcelforce",
        "delivery",
        (r"parcelforce|parcel force",),
        ("parcelforce.com",),
        host_substrings=("parcelforce",),
    ),
    Organisation(
        "dpd",
        "delivery",
        (r"dpd",),
        ("dpd.co.uk", "dpd.com", "dpdlocal.co.uk", "dpdgroup.com"),
        host_parts=("dpd",),
    ),
    Organisation(
        "evri",
        "delivery",
        (r"evri|hermes|my ?hermes",),
        ("evri.com", "myhermes.co.uk"),
        host_parts=("evri", "hermes"),
        host_substrings=("myhermes",),
    ),
    Organisation(
        "yodel", "delivery", (r"yodel",), ("yodel.co.uk",), host_parts=("yodel",)
    ),
    Organisation(
        "dhl", "delivery", (r"dhl",), ("dhl.com", "dhl.co.uk"), host_parts=("dhl",)
    ),
    Organisation(
        "fedex", "delivery", (r"fedex",), ("fedex.com",), host_parts=("fedex",)
    ),
    Organisation("ups", "delivery", (), ("ups.com",)),
    # Government and official bodies
    Organisation(
        "hmrc",
        "official",
        (r"hmrc|hm revenue|revenue (?:and|&) customs|inland revenue",),
        ("gov.uk",),
        host_parts=("hmrc",),
        host_substrings=("hmrevenue", "govuk", "gov-uk", "gov.uk"),
    ),
    Organisation(
        "dvla",
        "official",
        (r"dvla|dvsa",),
        ("gov.uk",),
        host_parts=("dvla", "dvsa"),
    ),
    Organisation(
        "dwp",
        "official",
        (r"dwp|department for work (?:and|&) pensions|jobcentre(?: plus)?",),
        ("gov.uk",),
        host_parts=("dwp",),
    ),
    Organisation(
        "tv_licensing",
        "official",
        (r"tv licensing",),
        ("tvlicensing.co.uk",),
        host_substrings=("tvlicensing", "tvlicence", "tv-licensing", "tvlicense"),
    ),
    Organisation(
        "nhs",
        "official",
        (r"nhs",),
        ("nhs.uk", "gov.uk", "nhs.net"),
        host_parts=("nhs",),
    ),
    Organisation(
        "ofgem",
        "official",
        (r"ofgem",),
        ("ofgem.gov.uk",),
        host_parts=("ofgem",),
    ),
    Organisation("tfl", "official", (r"tfl|transport for london",), ("tfl.gov.uk",)),
    # Banks and payment providers
    Organisation(
        "lloyds",
        "bank",
        (r"lloyds(?: bank)?",),
        ("lloydsbank.com", "lloydsbank.co.uk"),
        host_parts=("lloyds",),
        host_substrings=("lloydsbank",),
    ),
    Organisation(
        "natwest",
        "bank",
        (r"natwest|nat west",),
        ("natwest.com",),
        host_substrings=("natwest",),
    ),
    Organisation(
        "barclays",
        "bank",
        (r"barclays|barclaycard",),
        ("barclays.co.uk", "barclays.com", "barclaycard.co.uk"),
        host_substrings=("barclays", "barclaycard"),
    ),
    Organisation(
        "hsbc",
        "bank",
        (r"hsbc",),
        ("hsbc.co.uk", "hsbc.com"),
        host_parts=("hsbc",),
    ),
    Organisation(
        "santander",
        "bank",
        (r"santander",),
        ("santander.co.uk",),
        host_substrings=("santander",),
    ),
    Organisation(
        "halifax",
        "bank",
        (r"halifax",),
        ("halifax.co.uk",),
        host_parts=("halifax",),
    ),
    Organisation(
        "nationwide",
        "bank",
        (r"nationwide",),
        ("nationwide.co.uk",),
        host_parts=("nationwide",),
    ),
    Organisation(
        "monzo", "bank", (r"monzo",), ("monzo.com", "monzo.me"), host_parts=("monzo",)
    ),
    Organisation(
        "starling",
        "bank",
        (r"starling(?: bank)?",),
        ("starlingbank.com",),
        host_substrings=("starlingbank",),
    ),
    Organisation(
        "revolut",
        "bank",
        (r"revolut",),
        ("revolut.com", "revolut.me"),
        host_parts=("revolut",),
    ),
    Organisation("tsb", "bank", (r"tsb",), ("tsb.co.uk",), host_parts=("tsb",)),
    Organisation(
        "rbs",
        "bank",
        (r"rbs|royal bank of scotland",),
        ("rbs.co.uk",),
        host_parts=("rbs",),
    ),
    Organisation("first_direct", "bank", (r"first direct",), ("firstdirect.com",)),
    Organisation("metro_bank", "bank", (r"metro bank",), ("metrobankonline.co.uk",)),
    Organisation(
        "coop_bank",
        "bank",
        (r"co-?operative bank|co-?op bank",),
        ("co-operativebank.co.uk",),
    ),
    Organisation("virgin_money", "bank", (r"virgin money",), ("virginmoney.com",)),
    Organisation(
        "paypal",
        "bank",
        (r"paypal",),
        ("paypal.com", "paypal.co.uk", "paypal.me"),
        host_substrings=("paypal",),
    ),
    # Technology, retail and utilities
    Organisation(
        "amazon",
        "retail",
        (r"amazon(?: prime)?",),
        ("amazon.co.uk", "amazon.com", "amzn.to", "amzn.eu"),
        host_parts=("amazon", "amzn"),
    ),
    Organisation(
        "microsoft",
        "tech",
        (r"microsoft",),
        ("microsoft.com", "live.com", "office.com", "outlook.com"),
        host_substrings=("microsoft",),
    ),
    Organisation(
        "apple",
        "tech",
        (r"apple (?:id|pay|support|account)|icloud",),
        ("apple.com", "icloud.com"),
        host_parts=("apple", "icloud", "appleid"),
    ),
    Organisation(
        "netflix",
        "retail",
        (r"netflix",),
        ("netflix.com",),
        host_substrings=("netflix",),
    ),
    Organisation("bt", "tech", (r"bt (?:broadband|account|bill|group)",), ("bt.com",)),
    Organisation("sky", "tech", (r"sky (?:account|bill|tv|broadband)",), ("sky.com",)),
    Organisation(
        "virgin_media",
        "tech",
        (r"virgin media",),
        ("virginmedia.com",),
        host_substrings=("virginmedia",),
    ),
    Organisation("ee", "tech", (r"ee (?:account|bill)",), ("ee.co.uk",)),
    Organisation("o2", "tech", (r"o2",), ("o2.co.uk",)),
    Organisation(
        "vodafone",
        "tech",
        (r"vodafone",),
        ("vodafone.co.uk", "vodafone.com"),
        host_substrings=("vodafone",),
    ),
    Organisation(
        "british_gas",
        "energy",
        (r"british gas",),
        ("britishgas.co.uk",),
        host_substrings=("britishgas",),
    ),
    Organisation(
        "octopus",
        "energy",
        (r"octopus energy",),
        ("octopus.energy", "octopusenergy.com"),
        host_substrings=("octopusenergy",),
    ),
    Organisation(
        "edf", "energy", (r"edf(?: energy)?",), ("edfenergy.com",), host_parts=("edf",)
    ),
    Organisation(
        "eon",
        "energy",
        (r"e\.on(?: next)?",),
        ("eonnext.com", "eonenergy.com"),
    ),
    Organisation(
        "ovo", "energy", (r"ovo(?: energy)?",), ("ovoenergy.com",), host_parts=("ovo",)
    ),
    Organisation(
        "scottish_power",
        "energy",
        (r"scottish ?power",),
        ("scottishpower.co.uk",),
        host_substrings=("scottishpower",),
    ),
    # Marketplaces and messaging
    Organisation(
        "ebay", "marketplace", (r"ebay",), ("ebay.co.uk", "ebay.com"), ("ebay",)
    ),
    Organisation(
        "vinted",
        "marketplace",
        (r"vinted",),
        ("vinted.co.uk", "vinted.com"),
        host_parts=("vinted",),
    ),
    Organisation(
        "facebook",
        "marketplace",
        (r"facebook",),
        ("facebook.com", "fb.com", "fb.me", "messenger.com"),
        host_substrings=("facebook",),
    ),
    Organisation(
        "gumtree",
        "marketplace",
        (r"gumtree",),
        ("gumtree.com",),
        host_parts=("gumtree",),
    ),
    Organisation("whatsapp", "messaging", (), ("whatsapp.com", "wa.me"), ("whatsapp",)),
)

# Sectors whose names count as "a named organisation" for the link rules. A
# marketplace or chat app named in passing is too common to count.
_NAMED_ORG_SECTORS = frozenset(
    {"delivery", "official", "bank", "retail", "tech", "energy"}
)
_ORG_NAME_PATTERNS: tuple[tuple[Organisation, re.Pattern[str]], ...] = tuple(
    (org, _compile("|".join(org.names))) for org in ORGANISATIONS if org.names
)
OFFICIAL_DOMAINS: frozenset[str] = frozenset(
    domain for org in ORGANISATIONS for domain in org.domains
)

LINK_SHORTENERS: frozenset[str] = frozenset(
    {
        "bit.ly",
        "bitly.com",
        "tinyurl.com",
        "t.co",
        "goo.gl",
        "ow.ly",
        "is.gd",
        "v.gd",
        "cutt.ly",
        "rb.gy",
        "rebrand.ly",
        "shorturl.at",
        "tiny.cc",
        "buff.ly",
        "t.ly",
        "bit.do",
        "s.id",
        "lnkd.in",
        "shorte.st",
        "tr.im",
        "qr.ae",
        "urlz.fr",
        "x.co",
        "2u.pw",
    }
)
FREE_MAIL_DOMAINS: frozenset[str] = frozenset(
    {
        "gmail.com",
        "googlemail.com",
        "outlook.com",
        "hotmail.com",
        "hotmail.co.uk",
        "live.com",
        "live.co.uk",
        "yahoo.com",
        "yahoo.co.uk",
        "aol.com",
        "icloud.com",
        "proton.me",
        "protonmail.com",
        "mail.com",
        "gmx.com",
        "yandex.com",
    }
)
_RAW_IP_HOST = re.compile(r"(?:\d{1,3}\.){3}\d{1,3}")
_SUSPICIOUS_LINK_WORDS = re.compile(
    r"verify|verif|secure|login|log-in|signin|sign-in|account|refund|rebate|"
    r"claim|update|confirm|unlock|redeliver|reschedul|payment|billing|wallet|"
    r"support|parcel|track|fee|fine|penalt"
)
_LEET_DIGITS = str.maketrans({"0": "o", "3": "e", "5": "s", "1": "l"})


def _host_of(link: str) -> str:
    host = re.sub(r"^https?://", "", link)
    host = re.split(r"[/?#]", host, maxsplit=1)[0]
    host = host.rsplit("@", 1)[-1]
    host = host.split(":", 1)[0]
    return host.removeprefix("www.").strip(".,;:!?)('\"")


def _on_domain(host: str, domains: tuple[str, ...] | frozenset[str]) -> bool:
    return any(host == domain or host.endswith("." + domain) for domain in domains)


def _imitated_organisation(host: str) -> Organisation | None:
    """Return the organisation a host imitates without belonging to it."""

    if _on_domain(host, OFFICIAL_DOMAINS) or _on_domain(host, FREE_MAIL_DOMAINS):
        return None
    parts = set(re.split(r"[.\-_]", host))
    squashed = host.replace("_", "").translate(_LEET_DIGITS)
    for org in ORGANISATIONS:
        if parts.intersection(org.host_parts):
            return org
        if any(
            token in squashed or token in squashed.replace("-", "")
            for token in org.host_substrings
        ):
            return org
    return None


def _add(signals: dict[str, list[str]], key: str, text: str) -> None:
    matches = signals.setdefault(key, [])
    if text and text not in matches:
        matches.append(text)


def _link_signals(text: str, signals: dict[str, list[str]]) -> None:
    """Add link, email and organisation signals to ``signals`` in place."""

    named: list[Organisation] = []
    for org, pattern in _ORG_NAME_PATTERNS:
        for match in pattern.finditer(text):
            _add(signals, f"org_{org.sector}", match.group(0))
            if org.sector in _NAMED_ORG_SECTORS:
                _add(signals, "org_named", match.group(0))
                if org not in named:
                    named.append(org)

    email_spans: list[tuple[int, int]] = []
    for match in _EMAIL_PATTERN.finditer(text):
        email_spans.append(match.span())
        host = match.group(1).strip(".")
        if _imitated_organisation(host) is not None:
            _add(signals, "link_lookalike", match.group(0))
        if named and _on_domain(host, FREE_MAIL_DOMAINS):
            _add(signals, "org_freemail", match.group(0))

    hosts: list[str] = []
    for match in _LINK_PATTERN.finditer(text):
        if any(start <= match.start() < end for start, end in email_spans):
            continue
        link = match.group(0).rstrip(".,;:!?)('\"")
        host = _host_of(link)
        if not host:
            continue
        hosts.append(host)
        _add(signals, "link_any", link)
        official = _on_domain(host, OFFICIAL_DOMAINS)
        if not official:
            _add(signals, "link_unofficial", link)
        if _on_domain(host, LINK_SHORTENERS):
            _add(signals, "link_shortener", link)
        if _RAW_IP_HOST.fullmatch(host):
            _add(signals, "link_raw_ip", link)
        if _imitated_organisation(host) is not None:
            _add(signals, "link_lookalike", link)
        if not official and _SUSPICIOUS_LINK_WORDS.search(link):
            _add(signals, "link_suspicious_words", link)
        if not official and any(not _on_domain(host, org.domains) for org in named):
            _add(signals, "link_mismatched_org", link)

    if hosts and all(_on_domain(host, OFFICIAL_DOMAINS) for host in hosts):
        signals["links_all_official"] = list(signals["link_any"])


def find_signals(normalised_message: str) -> dict[str, list[str]]:
    """Return every signal present in a normalised message with its matched text."""

    signals: dict[str, list[str]] = {}
    for key, patterns in _COMPILED_SIGNALS.items():
        negatable = key in NEGATABLE_SIGNALS
        for pattern in patterns:
            for match in pattern.finditer(normalised_message):
                if negatable and _is_negated(normalised_message, match.start()):
                    continue
                _add(signals, key, match.group(0))
    _link_signals(normalised_message, signals)
    return signals


# ---------------------------------------------------------------------------
# Rules
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ScamRule:
    """A weighted combination of signals.

    ``all_of`` is a tuple of groups. The rule fires when every group has at
    least one of its signals present and none of the ``none_of`` signals is
    present. ``family`` names the scam family the rule belongs to, or is
    ``None`` for a generic warning sign. A ``supporting`` rule adds weight only
    when another, non-supporting rule has already fired.
    """

    category: str
    label: str
    family: str | None
    weight: int
    all_of: tuple[tuple[str, ...], ...]
    none_of: tuple[str, ...] = ()
    supporting: bool = False


_BANK = ("org_bank", "bank_generic", "fraud_team")
_AUTHORITY = (*_BANK, "org_police")
_OFFICIAL = ("org_official", "official_generic")
_COURIER = ("org_delivery", "parcel_context")
_LINK = ("link_unofficial", "link_reference")
_CONTACT = ("callback_request", "phone_number")
_TRADE = ("marketplace_context", "ticket_context", "rental_context")
_LURE = (
    "account_problem",
    "account_compromised",
    "delivery_problem",
    "delivery_fee_request",
    "payment_demand",
    "refund_offer",
    "credential_request",
    "claim_step",
    "prize_term",
    "urgency",
    "threat",
)

SCAM_RULES: tuple[ScamRule, ...] = (
    # --- Someone you know, on a new number ---------------------------------
    ScamRule(
        "family_new_number",
        "Relative or friend writing from a new number",
        "family_impersonation",
        30,
        (("family_address",), ("new_number",)),
    ),
    ScamRule(
        "new_number_money",
        "New number followed by a request for money",
        "family_impersonation",
        40,
        (("new_number",), ("money_request", "bank_transfer_request")),
    ),
    ScamRule(
        "busy_pretext_money",
        "Cannot talk, but needs money or a purchase",
        "family_impersonation",
        30,
        (
            ("busy_pretext",),
            ("money_request", "bank_transfer_request", "gift_card"),
        ),
    ),
    # --- Bank or police impersonation --------------------------------------
    ScamRule(
        "safe_account",
        "Request to move money into another account for protection",
        "bank_impersonation",
        65,
        (("safe_account",),),
    ),
    ScamRule(
        "authority_move_money",
        "Bank or police asking you to move your money",
        "bank_impersonation",
        45,
        (
            _AUTHORITY,
            ("move_money",),
            ("account_compromised", "protect_pretext", "urgency"),
        ),
    ),
    ScamRule(
        "bank_alert_action",
        "Bank security alert that asks you to act through the message",
        "bank_impersonation",
        35,
        (
            _BANK,
            ("account_compromised", "account_problem"),
            (*_LINK, "credential_request", "phone_number"),
        ),
        none_of=("links_all_official", "trusted_route"),
    ),
    ScamRule(
        "cash_handover",
        "Bank or police asking you to withdraw or hand over cash or cards",
        "bank_impersonation",
        50,
        (_AUTHORITY, ("cash_handover",)),
    ),
    ScamRule(
        "bank_alert_pressure",
        "Bank security alert with a deadline or threat",
        "bank_impersonation",
        25,
        (
            _BANK,
            ("account_compromised", "account_problem"),
            ("urgency", "threat"),
        ),
        none_of=("links_all_official", "trusted_route"),
    ),
    ScamRule(
        "authority_urgent_payment",
        "Bank, police or official body pressing for a transfer",
        "bank_impersonation",
        30,
        (
            (*_AUTHORITY, *_OFFICIAL),
            ("urgency", "threat"),
            ("money_request", "bank_transfer_request", "move_money"),
        ),
    ),
    # --- Codes and credentials ---------------------------------------------
    ScamRule(
        "code_share_request",
        "Request to share a passcode, PIN or card reader code",
        "otp_request",
        55,
        (("code_share_request",),),
    ),
    ScamRule(
        "credential_phish",
        "Request for login, card or bank details",
        "account_verification",
        40,
        (
            ("credential_request",),
            (
                *_LINK,
                "account_problem",
                "account_compromised",
                "refund_offer",
                "urgency",
                "threat",
            ),
        ),
        none_of=("links_all_official",),
    ),
    ScamRule(
        "account_lure_link",
        "Account problem with a link to fix it",
        "account_verification",
        40,
        (("account_problem",), _LINK),
        none_of=("links_all_official",),
    ),
    ScamRule(
        "account_lure_pressure",
        "Account problem with a deadline or threat",
        "account_verification",
        30,
        (
            ("account_problem",),
            ("urgency", "threat"),
            (*_CONTACT, "credential_request", "link_any", "link_reference"),
        ),
        none_of=("links_all_official",),
    ),
    # --- Official refunds and fines ----------------------------------------
    ScamRule(
        "official_refund",
        "Refund, rebate or support payment from an official body",
        "official_refund_fine",
        45,
        (
            ("refund_offer",),
            _OFFICIAL,
            (*_LINK, *_CONTACT, "credential_request", "urgency", "claim_step"),
        ),
        none_of=("links_all_official", "trusted_route"),
    ),
    ScamRule(
        "official_fine",
        "Official body demanding payment under threat or deadline",
        "official_refund_fine",
        40,
        (_OFFICIAL, ("payment_demand",), ("threat", "urgency")),
        none_of=("links_all_official",),
    ),
    # --- Parcels -----------------------------------------------------------
    ScamRule(
        "parcel_fee",
        "Fee to deliver, release or redeliver a parcel",
        "delivery_scam",
        40,
        (_COURIER, ("delivery_fee_request",)),
        none_of=("links_all_official",),
    ),
    ScamRule(
        "parcel_problem_link",
        "Delivery problem with a link that is not a known courier address",
        "delivery_scam",
        25,
        (_COURIER, ("delivery_problem",), _LINK),
        none_of=("links_all_official", "trusted_route"),
    ),
    # --- Tolls, parking and penalty charges --------------------------------
    ScamRule(
        "penalty_charge_demand",
        "Unpaid toll, parking or penalty charge notice",
        "penalty_charge",
        45,
        (
            ("pcn_context",),
            ("payment_demand", "threat", "urgency"),
            (*_LINK, *_CONTACT, "threat"),
        ),
        none_of=("links_all_official",),
    ),
    # --- Investment and crypto ---------------------------------------------
    ScamRule(
        "investment_guaranteed",
        "Investment with guaranteed or unusually high returns",
        "investment_scam",
        45,
        (("guaranteed_returns",), ("investment_context", "crypto_payment")),
    ),
    ScamRule(
        "investment_deposit",
        "Request to pay in to start an investment",
        "investment_scam",
        20,
        (
            ("guaranteed_returns",),
            ("money_request", "invest_call_to_action", "crypto_payment"),
        ),
    ),
    ScamRule(
        "withdrawal_fee",
        "Fee or tax to pay before money is released",
        "pig_butchering_crypto",
        50,
        (("withdrawal_fee",), ("investment_context", "winnings_context")),
        none_of=("loan_offer", "loan_easy"),
    ),
    ScamRule(
        "trading_mentor",
        "Contact steering you to a trading platform",
        "pig_butchering_crypto",
        35,
        (
            ("trading_mentor",),
            (
                "guaranteed_returns",
                "withdrawal_fee",
                "romance_affection",
                "invest_call_to_action",
                "crypto_payment",
            ),
        ),
    ),
    # --- Romance and hardship ----------------------------------------------
    ScamRule(
        "romance_hardship_money",
        "Affection, a sudden problem and a request for money",
        "romance_scam",
        50,
        (
            ("romance_affection",),
            ("hardship",),
            ("money_request", "help_request"),
        ),
    ),
    ScamRule(
        "hardship_help",
        "Urgent plea for help from someone locked out of their money",
        "romance_scam",
        25,
        (("hardship",), ("help_request",), ("urgency",)),
    ),
    ScamRule(
        "hardship_money",
        "Stranded or locked out, asking for money",
        "romance_scam",
        25,
        (("hardship",), ("money_request",)),
    ),
    ScamRule(
        "secret_hardship",
        "Request for help that must be kept secret",
        "romance_scam",
        35,
        (("secrecy",), ("hardship", "romance_affection")),
    ),
    # --- Tech support ------------------------------------------------------
    ScamRule(
        "remote_access_request",
        "Request to install remote access software or share your screen",
        "tech_support",
        30,
        (("remote_access_request",),),
    ),
    ScamRule(
        "remote_access_pretext",
        "Remote access wanted by a caller, company or support agent",
        "tech_support",
        30,
        (
            ("remote_access_request",),
            (
                "tech_org",
                "org_tech",
                "org_named",
                "tech_problem",
                "refund_offer",
                *_BANK,
                *_CONTACT,
            ),
        ),
    ),
    ScamRule(
        "tech_support_pretext",
        "Unexpected warning about a virus or hacked device",
        "tech_support",
        35,
        (
            ("tech_problem",),
            ("tech_org", "org_tech", *_CONTACT),
            (*_CONTACT, "remote_access_request", "link_unofficial", "payment_demand"),
        ),
    ),
    # --- Buying, selling and renting ---------------------------------------
    ScamRule(
        "ff_payment",
        "Sale or booking paid as a friends and family payment",
        "marketplace_scam",
        35,
        (("ff_payment",), ("pay_word",), (*_TRADE, "off_platform")),
    ),
    ScamRule(
        "off_platform",
        "Request to deal or pay outside the platform",
        "marketplace_scam",
        30,
        (("off_platform",), (*_TRADE, "pay_word", "bank_transfer_request")),
    ),
    ScamRule(
        "move_chat",
        "Buyer or seller moving the conversation to another channel",
        "marketplace_scam",
        30,
        (_TRADE, ("move_chat",)),
    ),
    ScamRule(
        "purchase_transfer",
        "Bank transfer requested for a sale, ticket or rental",
        "marketplace_scam",
        35,
        (
            _TRADE,
            ("bank_transfer_request",),
            ("deposit_upfront", "urgency", "off_platform", "move_chat"),
        ),
    ),
    ScamRule(
        "upfront_deposit",
        "Deposit wanted before you have seen the item or property",
        "marketplace_scam",
        30,
        (_TRADE, ("deposit_upfront",), ("money_request", "pay_word")),
    ),
    # --- Jobs --------------------------------------------------------------
    ScamRule(
        "job_upfront_fee",
        "Job that asks you to pay a fee or deposit first",
        "fake_job_task",
        45,
        (
            ("job_context", "task_work", "easy_pay", "unsolicited_recruit"),
            ("job_fee",),
        ),
    ),
    ScamRule(
        "task_job",
        "Paid online tasks offered out of the blue",
        "fake_job_task",
        35,
        (
            ("task_work",),
            ("job_context", "easy_pay"),
            ("messaging_app", "low_effort", "easy_pay", "unsolicited_recruit"),
        ),
    ),
    ScamRule(
        "easy_job_offer",
        "Unsolicited job offer with easy money",
        "fake_job_task",
        30,
        (
            ("job_context",),
            ("easy_pay",),
            ("low_effort", "messaging_app", "unsolicited_recruit"),
        ),
    ),
    # --- Loans -------------------------------------------------------------
    ScamRule(
        "advance_fee_loan",
        "Loan that needs a fee paid before release",
        "advance_fee_loan",
        50,
        (
            ("loan_offer", "loan_easy"),
            ("upfront_fee", "gift_card", "withdrawal_fee"),
        ),
    ),
    ScamRule(
        "loan_easy_contact",
        "Guaranteed loan with no checks",
        "advance_fee_loan",
        25,
        (("loan_easy",), (*_LINK, *_CONTACT, "messaging_app", "urgency")),
    ),
    # --- Prizes ------------------------------------------------------------
    ScamRule(
        "prize_claim",
        "Prize or lottery win you are asked to claim",
        "prize_lottery",
        45,
        (
            ("won_claim",),
            ("prize_term",),
            (
                *_LINK,
                *_CONTACT,
                "credential_request",
                "upfront_fee",
                "payment_demand",
                "urgency",
                "claim_step",
            ),
        ),
        none_of=("links_all_official",),
    ),
    ScamRule(
        "prize_fee",
        "Fee to release a prize or winnings",
        "prize_lottery",
        35,
        (
            ("prize_term",),
            ("upfront_fee", "withdrawal_fee"),
        ),
    ),
    # --- Payment methods ---------------------------------------------------
    ScamRule(
        "gift_card_codes",
        "Request to buy gift cards and send the codes",
        "payment_method",
        55,
        (("gift_card",), ("send_codes",)),
    ),
    ScamRule(
        "gift_card_payment",
        "Payment demanded in gift cards",
        "payment_method",
        45,
        (("gift_card_as_payment",),),
    ),
    ScamRule(
        "gift_card_pressure",
        "Urgent or secret request to buy gift cards",
        "payment_method",
        30,
        (("gift_card_buy",), ("urgency", "secrecy", "busy_pretext")),
    ),
    ScamRule(
        "crypto_atm",
        "Payment through a crypto cash machine",
        "payment_method",
        50,
        (
            ("crypto_atm",),
            ("payment_demand", "money_request", "crypto_payment", "threat", "urgency"),
        ),
    ),
    ScamRule(
        "crypto_payment_demand",
        "Organisation or debt to be paid in crypto",
        "payment_method",
        45,
        (
            ("crypto_payment",),
            (
                *_AUTHORITY,
                *_OFFICIAL,
                "org_named",
                "threat",
                "payment_demand",
                "tech_org",
            ),
        ),
    ),
    # --- Invoices ----------------------------------------------------------
    ScamRule(
        "invoice_redirection",
        "Changed bank details for a payment you owe",
        "invoice_redirection",
        50,
        (("bank_details_change",), ("invoice_context",)),
    ),
    # --- Generic warning signs ---------------------------------------------
    ScamRule(
        "lookalike_link",
        "Link or email address that imitates a known organisation",
        None,
        40,
        (("link_lookalike",),),
    ),
    ScamRule(
        "raw_ip_link",
        "Link to a numeric address instead of a named website",
        None,
        35,
        (("link_raw_ip",),),
    ),
    ScamRule(
        "mismatched_org_link",
        "Link or email address that does not belong to the organisation named",
        None,
        35,
        (("link_mismatched_org", "org_freemail"), _LURE),
        none_of=("link_lookalike",),
    ),
    ScamRule(
        "shortened_link",
        "Shortened link that hides where it goes",
        None,
        25,
        (("link_shortener",), (*_LURE, "org_named", "parcel_context")),
    ),
    ScamRule(
        "suspicious_link_words",
        "Unfamiliar link dressed up with words such as verify or secure",
        None,
        20,
        (
            ("link_suspicious_words",),
            (
                "org_named",
                "account_problem",
                "urgency",
                "payment_demand",
                "credential_request",
                "refund_offer",
            ),
        ),
        none_of=("link_lookalike", "link_raw_ip", "link_shortener"),
    ),
    ScamRule(
        "bank_secrecy",
        "Told to hide the payment from your bank",
        None,
        45,
        (("bank_secrecy",),),
    ),
    ScamRule(
        "secrecy_money",
        "Money request that must be kept secret",
        None,
        30,
        (
            ("secrecy",),
            (
                "money_request",
                "payment_demand",
                "gift_card",
                "move_money",
                "bank_transfer_request",
            ),
        ),
    ),
    ScamRule(
        "pressure_payment",
        "Payment demanded with a threat and a deadline",
        None,
        30,
        (("threat",), ("payment_demand",), ("urgency",)),
    ),
    # --- Supporting signs: counted only alongside another rule -------------
    ScamRule(
        "urgency",
        "Urgency or a deadline",
        None,
        10,
        (("urgency",),),
        supporting=True,
    ),
    ScamRule(
        "threat",
        "Threat of a penalty, closure or legal action",
        None,
        10,
        (("threat",),),
        supporting=True,
    ),
    ScamRule(
        "secrecy",
        "Request for secrecy",
        None,
        12,
        (("secrecy",),),
        supporting=True,
    ),
    ScamRule(
        "unfamiliar_link",
        "Link to an address the checker does not recognise",
        None,
        8,
        (("link_unofficial",),),
        none_of=(
            "link_lookalike",
            "link_raw_ip",
            "link_shortener",
            "link_mismatched_org",
            "link_suspicious_words",
        ),
        supporting=True,
    ),
    ScamRule(
        "contact_request",
        "Asks you to call or reply using details in the message",
        None,
        6,
        (_CONTACT,),
        supporting=True,
    ),
)

RULE_COUNT: int = len(SCAM_RULES)
_MAX_MATCHES_PER_RULE = 6


def _evaluate(rule: ScamRule, signals: dict[str, list[str]]) -> dict[str, Any] | None:
    if any(key in signals for key in rule.none_of):
        return None

    matches: list[str] = []
    fired_signals: list[str] = []
    for group in rule.all_of:
        present = [key for key in group if key in signals]
        if not present:
            return None
        for key in present:
            fired_signals.append(key)
            for text in signals[key]:
                if text not in matches:
                    matches.append(text)

    return {
        "category": rule.category,
        "label": rule.label,
        "explanation": EXPLANATION_TEMPLATES.get(rule.category, rule.label),
        "family": rule.family,
        "matches": matches[:_MAX_MATCHES_PER_RULE],
        "signals": fired_signals,
        "weight": rule.weight,
        "supporting": rule.supporting,
    }


def analyse_message(message: str) -> tuple[list[dict[str, Any]], dict[str, list[str]]]:
    """Return the fired rules and every signal found in a message.

    The first item is what ``detect_red_flags`` returns. The second maps each
    signal that was present to its matched text, whether or not a rule used
    it. The classifier reads it to decide which scam family fits.
    """

    signals = find_signals(normalise_message(message))
    fired = [
        flag for rule in SCAM_RULES if (flag := _evaluate(rule, signals)) is not None
    ]
    if not any(not flag["supporting"] for flag in fired):
        return [], signals
    return fired, signals


def detect_red_flags(message: str) -> list[dict[str, Any]]:
    """Return every rule that fires on a message.

    Each entry reports the rule (``category`` and ``label``), a plain
    ``explanation``, its scam ``family``, the ``matches`` (the exact
    normalised text that satisfied the rule), the ``signals`` involved and
    the ``weight`` added to the score. An
    empty list means that none of the ``RULE_COUNT`` rules matched. It does
    not mean the message is genuine.
    """

    return analyse_message(message)[0]
