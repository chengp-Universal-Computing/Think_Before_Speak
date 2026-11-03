"""Deterministic elicitor v2 (candidate ``det_v2``; not the default, not used by the gates).

Designed from the failure analysis of the champion (``tbs.elicitation``, ``det_v1``) on
elicitation benchmark v2 (EXP-0005), where it scored F1 0.29 against two blind labellers.
That makes v2 its development set: its v2 score is in-sample and is not evidence. It is
evaluated on the fresh v3 set (EXP-0007). Changes from det_v1, one per known failure mode:

1. Acronyms: SQL keywords, HTTP methods, emphasis words in capitals and a long list of
   widely used software, business and everyday abbreviations count as known. Two-letter
   tokens, tokens next to a known capitalised keyword, and tokens inside `code` are skipped.
2. Vague words are flagged only where they state a requirement: comparatives
   ("make it faster"), "<word> enough", degree adverbs ("dropped significantly"),
   quality adjectives after a requirement verb ("keep it snappy"), vague-goal verbs
   ("polish", "improve") and vague place or approximation words ("somewhere", "-ish").
   Bare quantity words ("some", "a few") and urgency words ("quickly", "asap") are not.
3. A number, weekday or month cancels a vague word or a limit only when it is near it
   (within a few words), not anywhere in the sentence.
4. Placeholders include ``{{name}}``, ``[DATE]``, ``[client name]``, ``<owner>`` and
   "N days". Path parameters (``/users/<id>``), indexing (``a[i]``), empty brackets,
   HTML tags and markdown links are not placeholders.
5. References to other people's decisions or earlier conversations ("the cap Denise gave
   us", "what Dmitri suggested", "whatever we agreed", "the format they usually like",
   "we used last year", "per our call") are dangling references. A bare "the same" is not.
6. Unquantified limits get a short noun-phrase span ("the audit deadline") instead of the
   whole sentence.
7. Opening pronouns ("Can you fix it?", "This keeps failing") are flagged only when used as
   pronouns, with no noun phrase before them, and not as an expletive "it" ("It would be
   great if ...").
"""

from __future__ import annotations

import re

from ..elicitation import Ambiguity, ElicitationResult, propose_concepts, split_sentences

NAME = "det_v2"

# ---- acronyms -------------------------------------------------------------------------

SQL_HTTP = set("""
SELECT FROM WHERE AND OR NOT NULL IS IN LIKE ILIKE JOIN INNER OUTER LEFT RIGHT FULL CROSS ON USING
GROUP ORDER BY HAVING LIMIT OFFSET FETCH INSERT INTO VALUES UPDATE SET DELETE CREATE ALTER DROP
TABLE INDEX VIEW UNIQUE PRIMARY KEY FOREIGN REFERENCES CONSTRAINT DEFAULT CHECK ASC DESC DISTINCT
COUNT SUM AVG MIN MAX CASE WHEN THEN ELSE END AS UNION ALL ANY EXISTS BETWEEN CASCADE TRUNCATE
BEGIN COMMIT ROLLBACK TRANSACTION GRANT REVOKE WITH RETURNING CONCURRENTLY IF VARCHAR CHAR TEXT
INT INTEGER BIGINT SMALLINT BOOLEAN BOOL FLOAT DOUBLE DECIMAL NUMERIC TIMESTAMP TIMESTAMPTZ DATE
TIME INTERVAL JSONB UUID SERIAL COALESCE EXPLAIN ANALYZE VACUUM UPSERT MERGE PARTITION OVER ROW
ROWS TRUE FALSE LATERAL NULLS FIRST LAST SCHEMA DATABASE COLUMN ADD RENAME TO TYPE ENUM
GET POST PUT PATCH HEAD OPTIONS TRACE CONNECT
""".split())
EMPHASIS = set("""
NO NEVER ALWAYS ONLY MUST DO DONT NEW OLD NONE YES NOTE WARNING IMPORTANT URGENT PLEASE STOP DONE
VALID INVALID THE THIS THAT FOR NOW ASAP EOD EOW COB OOO FYI TBH IMO IMHO BTW AFAIK LGTM WIP TLDR
README CHANGELOG LICENSE DEBUG INFO WARN ERROR FATAL CRITICAL OK
""".split())
KNOWN_ACRONYMS = set("""
API SDK CLI GUI IDE URL URI DNS CDN TLS SSL SSH SFTP FTP HTTP HTTPS REST RPC GRPC SOAP JSON YAML
TOML XML HTML CSS SCSS SASS SVG PNG JPG JPEG GIF PDF CSV TSV ZIP TAR GZIP UTF ASCII JWT OAUTH SAML
SSO MFA OTP TOTP RBAC ACL IAM KMS HSM PKI CSR CRL AES RSA SHA HMAC ECDSA CVE CVSS OWASP XSS CSRF
CORS DDOS WAF VPN VPC NAT LAN WAN TCP UDP ICMP MTU TTL QPS RPS TPS RPM CPU GPU TPU RAM ROM SSD
HDD NVME IOPS NFS SMB RAID POSIX UNIX BSD GNU NPM PIP YARN PNPM GCC LLVM JVM JDK JRE JIT AOT WASM
DOM AJAX SPA PWA SSR SSG SEO CMS CRM ERP CRUD ORM SQL NOSQL DBA ETL ELT OLAP OLTP CDC DAG SLA SLO
SLI KPI OKR ROI MVP POC PRD RFC ADR SOW SOP UAT TDD BDD DDD CICD SRE NOC SOC SIEM EDR MDM LDAP
DHCP NTP SMTP IMAP MIME SPF DKIM DMARC SMS MMS VOIP SIP RTP HLS AWS GCP GCS ECS EKS AKS GKE ECR
ELB ALB NLB RDS SQS SNS ARN AMI EBS EFS OCI LTS EOL UUID GUID ULID UTC GMT PST PDT EST EDT CST CDT
MST MDT CET CEST BST IST JST AEST ISO IEEE ANSI NAN EOF CRLF BOM REPL OOM PID TID UID GID ENV PATH
NLP LLM GPT RAG OCR ASR TTS CNN RNN LSTM GAN SVM PCA ROC AUC MSE RMSE MAE MAPE NDCG MRR BLEU ROUGE
ONNX CUDA FLOPS EDA CTR CVR CPC CPM CPA CAC LTV ARR ARPU DAU MAU WAU NPS CSAT GMV AOV SKU UPC EAN
RFP RFQ NDA MSA DPA GDPR CCPA HIPAA PCI DSS SOX PII PHI KYC AML IBAN SWIFT BIC ACH SEPA EFT ATM
VAT GST HST EIN SSN IRS HMRC LLC LLP INC LTD PLC CEO CTO CFO COO CIO CISO CMO CPO CRO SVP EVP TPM
HRIS PTO WFH USA NYC NHS BBC FAQ DIY RSVP PIN AKA DOB MBA PHD MSC BSC GPA CPA SAT GRE GMAT IELTS
TOEFL ATS SAAS PAAS IAAS SME MSRP APR APY EBITDA YOY MOM QOQ YTD MTD QTD EOQ EOY RACI SWOT CSM
ABI ASAP CRON CSPRNG DMZ GIS GPS HDMI IOT USB WIFI LED LCD OLED IPA APK AAB MDN RSS ATOM SMTP DOI
ISBN ESG ETF IPO CPI GDP PDF HVAC MLOPS DEVOPS SECOPS FINOPS AIOPS UX GQL GRPC ELK APM RUM SAST
DAST SBOM SCA RCA MTTR MTTD MTBF RTO RPO HA DR BCP SPOF LRU LFU FIFO LIFO TOCTOU ACID BASE CAP
CQRS MVC MVVM SOLID DRY KISS YAGNI DTO DAO POJO JSX TSX SCM VCS GIT LFS
USD EUR GBP JPY CAD AUD CHF CNY INR KIB MIB GIB TIB
""".split())
COMMON_CAPS = SQL_HTTP | EMPHASIS | KNOWN_ACRONYMS
ACRONYM_RE = re.compile(r"(?<![\w/.\-$@#])([A-Z]{3,6})(s?)(?![\w\-])")

# ---- vague ----------------------------------------------------------------------------

COMPARATIVES = {"faster", "quicker", "better", "cleaner", "simpler", "nicer", "smoother", "snappier",
                "safer", "cheaper", "smaller", "lighter", "leaner", "tighter", "sooner", "prettier"}
MORE_LESS_ADJ = {"robust", "reliable", "readable", "efficient", "performant", "scalable", "secure",
                 "stable", "responsive", "intuitive", "user-friendly", "maintainable", "consistent",
                 "accurate", "professional", "polished", "modern", "flexible", "resilient", "useful",
                 "helpful", "visible", "prominent", "aggressive", "conservative", "frequent",
                 "frequently", "often", "engaging", "compelling", "noticeable", "obvious", "clear"}
QUALITY_ADJ = {"fast", "quick", "snappy", "responsive", "robust", "scalable", "efficient", "performant",
               "secure", "reliable", "stable", "clean", "tidy", "simple", "easy", "intuitive",
               "user-friendly", "modern", "flexible", "lightweight", "seamless", "polished", "nice",
               "good", "decent", "reasonable", "appropriate", "sensible", "acceptable", "readable",
               "smooth", "small", "cheap", "affordable", "safe", "solid", "manageable", "presentable"}
REQUIREMENT_FRAME = {"be", "is", "are", "being", "been", "stay", "stays", "remain", "remains", "keep",
                     "keeps", "make", "makes", "making", "look", "looks", "feel", "feels", "seem",
                     "seems", "more", "less", "very", "really", "super", "pretty", "reasonably",
                     "fairly", "sufficiently", "too", "quite", "nice"}
DEGREE_ADVERBS = {"significantly", "dramatically", "noticeably", "substantially", "considerably",
                  "drastically", "massively", "hugely", "meaningfully", "materially", "sharply",
                  "greatly", "heavily"}
FREQUENCY_MANNER = {"regularly", "periodically", "frequently", "occasionally", "properly",
                    "appropriately", "reasonably"}
GOAL_VERBS = ("improve", "improves", "improving", "polish", "tidy up", "spruce up", "beef up",
              "streamline", "optimize", "optimise", "speed up", "revamp", "jazz up", "freshen up",
              "tweak", "clean up the look", "modernize", "modernise")
VAGUE_PHRASES = ("as needed", "as appropriate", "where appropriate", "when needed", "if needed",
                 "and so on", "etc", "and stuff", "or something", "or so", "somewhere", "somehow",
                 "something like", "a handful of", "a bunch of", "at some point", "sometime")
ENOUGH_EXCLUDE = {"fair", "sure", "oddly", "funnily", "interestingly", "strangely", "curiously",
                  "ironically", "sadly", "weirdly", "not", "is", "be", "have", "has", "had", "with",
                  "of", "about", "than", "and", "or", "the", "a", "just", "been", "was", "are"}
ISH_RE = re.compile(r"\b[\w:]+-?ish\b", re.I)
ISH_NOT = {"english", "spanish", "polish", "finish", "publish", "establish", "british", "irish",
           "danish", "swedish", "turkish", "jewish", "foolish", "selfish", "wish", "fish", "dish",
           "punish", "vanish", "furnish", "accomplish", "abolish", "cherish", "relish", "nourish",
           "flourish", "diminish", "replenish", "demolish", "astonish", "admonish", "squish",
           "outlandish", "ish", "kurdish", "flemish", "scottish", "finnish", "rubbish", "radish",
           "lavish", "garish", "feverish", "sluggish", "stylish", "childish", "amateurish",
           "brandish", "embellish", "extinguish", "languish", "anguish", "skittish", "devilish"}

# ---- references, limits, placeholders --------------------------------------------------

_ACTOR = (r"(?:we|you|they|he|she|I|legal|security|finance|management|change management|leadership|"
          r"product|design|marketing|sales|support|compliance|ops|risk|procurement|the team|the client|"
          r"the customer|the vendor|the board|my (?:manager|boss|lead|team)|our (?:manager|lead|team|"
          r"client|customer)|[A-Z][a-z]+(?: [A-Z][a-z]+)?)")
_VERB = (r"(?:agreed(?: on| to)?|decided(?: on)?|discussed|suggested|proposed|mentioned|recommended|"
         r"landed on|settled on|came up with|picked|chose|asked for|requested|approved|"
         r"signed off(?: on)?|gave us|gave me|sent(?: over| us| me)?|shared|wrote|drafted|"
         r"put together|talked about|flagged|outlined|specified|said|like|liked|prefer|prefers|"
         r"wanted|told us|told me|quoted)")
DECISION_RE = re.compile(r"\b(?:the|that|this|those|these|whatever|what|which|whichever|how)\s+"
                         r"(?:(?!(?:like|as|the|that|this|those|these|whatever|what|which)\b)[\w'-]+\s+){0,4}?" + _ACTOR + r"\s+(?:(?:usually|already|originally|"
                         r"just|all|both|last|previously|eventually|finally)\s+)?" + _VERB + r"\b")
CONTEXT_RE = re.compile(
    r"\b(?:(?:as|like) (?:before|usual|last time|we discussed|discussed|we talked about|agreed|planned)"
    r"|last time|as discussed|the usual"
    r"|per (?:our|my|your|the) (?:call|conversation|discussion|chat|meeting|email|thread|sync|standup)"
    r"|(?:we|you|I|they) used (?:last|before|previously))\b", re.I)
_LIMIT = (r"(?:budget|deadline|cutoff|cut-off|limit|cap|threshold|quota|SLA|SLO|timeline|timeframe|"
          r"time frame|ceiling|allowance|(?:retention|maintenance|release|change|freeze|deploy|"
          r"deployment|rollout|migration|booking|delivery|return|refund|grace|submission|time) window)")
LIMIT_RE = re.compile(r"\b(?:(?:the|our|their|my|your|its|that|this)\s+(?:[\w-]+\s+){0,2}?" + _LIMIT
                      + r"|(?:within|under|over|on) budget)\b", re.I)
DOCUMENT_VERBS = {"rework", "review", "update", "prepare", "create", "write", "draft", "send", "share",
                  "build", "plan", "track", "set", "adjust", "revise", "edit", "check", "compare", "cut",
                  "increase", "reduce", "raise", "lower", "extend", "change", "move", "approve", "redo"}
LIMIT_NOT_BEFORE = {"rate", "memory", "line", "character", "length", "size", "file", "upload",
                    "recursion", "connection", "request", "timeout"}
PLACEHOLDER_RE = re.compile(
    r"\{\{[^{}]{1,40}\}\}"
    r"|(?<![\w\]])\[(?:[A-Z][A-Z0-9 _/-]{1,30}|[a-z][a-z _/]{1,30})\](?![(+*?{])"
    r"|(?<![\w/])<[A-Za-z][\w -]{1,30}>"
    r"|\b(?:TBD|TBC|TBA|TODO|FIXME|XXX)\b|\?{3,}"
    r"|\b[NX] (?:days?|hours?|minutes?|mins?|seconds?|secs?|weeks?|months?|years?|times|items|users|"
    r"requests|retries|attempts|rows|records|percent)\b|\bX%|\$X+\b")
HTML_TAGS = {"div", "span", "br", "p", "a", "img", "ul", "ol", "li", "table", "tr", "td", "th", "input",
             "button", "form", "head", "body", "html", "script", "style", "template", "slot", "section",
             "header", "footer", "nav", "main", "h1", "h2", "h3", "label", "select", "option", "textarea"}

# ---- pronouns -------------------------------------------------------------------------

PRONOUNS = {"it", "this", "that", "they", "them", "these", "those"}
PRONOUN_NEXT = {"", ".", "?", "!", ",", ";", ":", "is", "was", "are", "were", "isn't", "wasn't",
                "when", "before", "after", "by", "for", "to", "and", "so", "again", "today", "tomorrow",
                "asap", "soon", "now", "first", "please", "too", "also", "up", "out", "over", "in",
                "on", "at", "with", "from", "into", "if", "because", "since", "until", "keeps",
                "kept", "broke", "breaks", "needs", "should", "still", "has", "had", "seems", "looks",
                "one", "thing", "stuff", "work", "works", "working", "failed", "fails", "crashed",
                "doesn't", "didn't", "won't", "can't", "isn't", "happened", "happens", "again"}
EXPLETIVE_NEXT = {"would", "'d", "might", "may", "seems", "seem", "looks", "appears", "turns"}
EXPLETIVE_AFTER_IS = {"important", "worth", "possible", "fine", "okay", "ok", "time", "likely",
                      "unclear", "clear", "essential", "crucial", "critical", "best", "better",
                      "easier", "harder", "hard", "difficult", "great", "nice", "helpful", "useful",
                      "not", "been", "about", "a", "an", "the", "going", "probably", "also", "just"}
DETERMINERS = {"the", "a", "an", "my", "our", "your", "their", "his", "her", "its", "some", "each",
               "every", "all", "both", "any"}

NUMBER_WORDS = {"two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
                "twelve", "fifteen", "twenty", "thirty", "forty", "fifty", "hundred", "thousand",
                "million", "billion", "half", "double", "twice", "triple", "dozen"}
DATE_WORDS = {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "january",
                "february", "march", "april", "may", "june", "july", "august", "september", "october",
                "november", "december", "tomorrow", "today", "tonight", "noon", "midnight"}
TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9'\-]*|[^\sA-Za-z0-9]")
CODE_RE = re.compile(r"`[^`]*`")


def _mask_code(s: str) -> str:
    return CODE_RE.sub(lambda m: " " * len(m.group(0)), s)


def _tokens(s: str) -> list[tuple[str, int, int]]:
    return [(m.group(0), m.start(), m.end()) for m in TOKEN_RE.finditer(s)]


QUANT_LINKS = {"than", "under", "below", "over", "above", "within", "to", "by", "at", "of", "around",
               "about", "from", "for", "least", "most", "max", "maximum", "minimum", "min", "(", ":",
               "=", "~", "<", ">", "-", "x"}


def _is_quantity(tok: str, dates: bool = False) -> bool:
    low = tok.lower()
    return bool(re.search(r"\d", tok)) or low in NUMBER_WORDS or tok in ("%", "$") or \
        (dates and low in DATE_WORDS)


def _span_index(toks: list[tuple[str, int, int]], start: int, end: int) -> list[int]:
    return [i for i, (_, s, e) in enumerate(toks) if s < end and e > start]


def _quantity_near(toks: list[tuple[str, int, int]], start: int, end: int,
                   before: int = 3, after: int = 6) -> bool:
    """For limits: a number, number word, weekday, month or % within a few tokens."""
    idx = _span_index(toks, start, end)
    if not idx:
        return False
    lo, hi = max(0, idx[0] - before), min(len(toks), idx[-1] + 1 + after)
    return any(_is_quantity(t, dates=True) for t, _, _ in toks[lo:hi])


def _vague_quantified(toks: list[tuple[str, int, int]], start: int, end: int) -> bool:
    """For vague words: a number right before it ("2x faster", "50% smaller"), or a linking
    word followed by a number right after it ("faster than 200 ms", "fast enough for 10k
    users"). Dates and version numbers further away ("before 5.3 goes out") do not count."""
    idx = _span_index(toks, start, end)
    if not idx:
        return False
    if any(_is_quantity(t) for t, _, _ in toks[max(0, idx[0] - 2):idx[0]]):
        return True
    after = toks[idx[-1] + 1: idx[-1] + 5]
    for k, (t, _, _) in enumerate(after):
        if t.lower() in QUANT_LINKS and any(_is_quantity(x) for x, _, _ in after[k + 1:k + 4]):
            return True
    return False


class _Collector:
    def __init__(self) -> None:
        self.found: list[Ambiguity] = []
        self._spans: list[tuple[int, int, int]] = []
        self._seen: set[tuple[str, str]] = set()

    def add(self, kind: str, sent_idx: int, start: int, end: int, span: str, question: str) -> None:
        key = (kind, " ".join(span.lower().split()))
        if key in self._seen:
            return
        if any(i == sent_idx and start < e and end > s for i, s, e in self._spans):
            return  # overlaps an issue already reported in this sentence
        self._seen.add(key)
        self._spans.append((sent_idx, start, end))
        self.found.append(Ambiguity(kind, span, sent_idx, question))

    def has(self, kind: str, sent_idx: int) -> bool:
        return any(a.kind == kind and a.sentence_index == sent_idx for a in self.found)


def _placeholders(c: _Collector, i: int, s: str) -> None:
    code = [(m.start(), m.end()) for m in CODE_RE.finditer(s)]
    for m in PLACEHOLDER_RE.finditer(s):
        tok = m.group(0)
        if tok.startswith("<") and tok[1:-1].strip().lower() in HTML_TAGS:
            continue
        if tok[0] in "<[" and any(a <= m.start() < b for a, b in code):
            continue  # "<id>" or "[i]" inside `code` is syntax, not an unfilled slot
        c.add("placeholder", i, m.start(), m.end(), tok, f'"{tok}" is a placeholder. What value should replace it?')


def _references(c: _Collector, i: int, s: str) -> None:
    for m in DECISION_RE.finditer(s):
        span = m.group(0)
        c.add("dangling_reference", i, m.start(), m.end(), span,
              f'"{span}" points to a decision or source the receiver has not seen. What exactly is it?')
    for m in CONTEXT_RE.finditer(s):
        c.add("dangling_reference", i, m.start(), m.end(), m.group(0),
              f'"{m.group(0)}" assumes shared history. What exactly does it refer to?')


def _limits(c: _Collector, i: int, s: str, toks: list) -> None:
    for m in LIMIT_RE.finditer(s):
        before = s[:m.start()].split()
        if before and before[-1].lower() in LIMIT_NOT_BEFORE | DOCUMENT_VERBS:
            continue  # "the rate limit" is a named setting; "rework the budget" names a document
        words = m.group(0).split()
        if len(words) >= 2 and words[-2].lower() in LIMIT_NOT_BEFORE:
            continue
        if _quantity_near(toks, m.start(), m.end(), before=3, after=6):
            continue
        c.add("unquantified", i, m.start(), m.end(), m.group(0),
              f'"{m.group(0)}" has no value in the text. What is it exactly?')


def _acronyms(c: _Collector, i: int, s: str, full_text: str, defined: set[str]) -> None:
    masked = _mask_code(s)
    caps = [(m.group(1), m.start(), m.end()) for m in ACRONYM_RE.finditer(masked)]
    for k, (ac, st, en) in enumerate(caps):
        if ac in COMMON_CAPS or ac.lower() in defined:
            continue
        neighbours = [caps[j][0] for j in (k - 1, k + 1) if 0 <= j < len(caps)
                      and abs(caps[j][1] - (st if j < k else en)) <= 2 + len(caps[j][0])]
        if any(n in SQL_HTTP or n in EMPHASIS for n in neighbours):
            continue  # part of an SQL statement or a capitalised phrase
        if re.search(r"\(\s*" + re.escape(ac) + r"s?\s*\)", full_text) or \
                re.search(r"\b" + re.escape(ac) + r"s?\s*\([^)]{3,}\)", full_text):
            continue  # defined inline
        c.add("undefined_acronym", i, st, en, ac, f'What does "{ac}" stand for here?')


def _vague(c: _Collector, i: int, s: str) -> None:
    masked = _mask_code(s)
    low = masked.lower()
    toks = _tokens(masked)
    words = [(t.lower(), st, en) for t, st, en in toks]

    def flag(st: int, en: int, why: str) -> None:
        span = masked[st:en]
        c.add("vague", i, st, en, span, f'"{span}" {why}')

    for ph in VAGUE_PHRASES:
        for m in re.finditer(r"(?<![a-z])" + re.escape(ph) + r"(?![a-z])", low):
            if ph == "or so" and _quantity_near(toks, m.start(), m.end(), before=3, after=0):
                continue  # "10 minutes or so" gives a number
            flag(m.start(), m.end(), "is open-ended. What exactly is meant?")
    for m in ISH_RE.finditer(masked):
        if m.group(0).lower() not in ISH_NOT:
            flag(m.start(), m.end(), "is approximate. What exact value is meant?")
    for k, (w, st, en) in enumerate(words):
        prev = [x[0] for x in words[max(0, k - 3):k]]
        nxt = words[k + 1][0] if k + 1 < len(words) else ""
        if w in COMPARATIVES:
            if w == "better" and (nxt in {"yet", "off"} or (prev and prev[-1] in {"had", "'d", "you'd"})):
                continue
            if not _vague_quantified(toks, st, en):
                flag(st, en, "has no target. How much, measured how?")
        elif w in ("more", "less") and nxt in MORE_LESS_ADJ:
            nen = words[k + 1][2]
            if not _vague_quantified(toks, st, nen):
                flag(st, nen, "has no target. What would count as enough?")
        elif w == "enough" and k > 0 and words[k - 1][0].isalpha() and words[k - 1][0] not in ENOUGH_EXCLUDE \
                and words[k - 1][0] not in DETERMINERS:
            if nxt == "to":
                continue  # "short enough to read on a phone" states its criterion
            if not _vague_quantified(toks, words[k - 1][1], en):
                flag(words[k - 1][1], en, "has no threshold. What counts as enough?")
        elif w in DEGREE_ADVERBS:
            if not _vague_quantified(toks, st, en):
                flag(st, en, "has no threshold. By how much?")
        elif w in FREQUENCY_MANNER:
            if not _vague_quantified(toks, st, en):
                flag(st, en, "has no criterion. How often or to what standard?")
        elif w in QUALITY_ADJ and any(p in REQUIREMENT_FRAME for p in prev):
            if nxt == "enough":
                continue  # handled by the "enough" rule
            if not _vague_quantified(toks, st, en):
                flag(st, en, "is not checkable. What measurable criterion defines it?")
    # A vague-goal verb usually restates the same open criterion as another vague word in its
    # sentence ("speed up ... so it's fast enough"), so it is reported only when it is alone.
    if c.has("vague", i):
        return
    for ph in GOAL_VERBS:
        for m in re.finditer(r"(?<![a-z])" + re.escape(ph) + r"(?![a-z])", low):
            if not _vague_quantified(toks, m.start(), m.end()):
                flag(m.start(), m.end(), "has no success criterion. What result counts as done?")


def _opening_pronoun(c: _Collector, s: str, text: str) -> None:
    """A pronoun in the opening sentence that has nothing to refer to.

    Only the first four tokens, or "it"/"this"/"that" ending a clause ("Can you fix it?"),
    and only before any determiner, name or code. "This"/"these" that point forward to a
    colon or a code block ("This is wrong for empty lists:") are not flagged."""
    masked = _mask_code(s)
    toks = _tokens(masked)
    forward = s.rstrip().endswith(":") or "```" in text
    for k, (t, st, en) in enumerate(toks):
        w = t.lower()
        if w in DETERMINERS or (k > 0 and t[:1].isupper() and t.lower() not in PRONOUNS) or "`" in s[:st]:
            return  # a noun phrase or name came first; later pronouns may refer to it
        if w not in PRONOUNS:
            continue
        nxt = toks[k + 1][0].lower() if k + 1 < len(toks) else ""
        nxt2 = toks[k + 2][0].lower() if k + 2 < len(toks) else ""
        if k > 3 and not (w in {"it", "this", "that"} and nxt in {"", ".", "?", "!", ","}):
            continue
        if w == "it":
            if nxt in EXPLETIVE_NEXT or (nxt in {"is", "'s", "was"} and nxt2 in EXPLETIVE_AFTER_IS):
                return
        elif w in {"this", "that", "these", "those"} and nxt not in PRONOUN_NEXT:
            return  # a determiner: "this endpoint ..."
        elif w == "that" and k > 0 and nxt not in {"", ".", "?", "!", ","}:
            return  # "that" inside a clause is usually a conjunction or relative pronoun
        if w in {"this", "these"} and forward:
            return
        c.add("dangling_reference", 0, st, en, t, f'"{t}" refers to something not stated. What does it refer to?')
        return


def detect_ambiguities(sentences: list[str], defined_terms: set[str] | None = None) -> list[Ambiguity]:
    defined = {t.lower() for t in (defined_terms or set())}
    full_text = " ".join(sentences)
    c = _Collector()
    for i, s in enumerate(sentences):
        toks = _tokens(_mask_code(s))
        _placeholders(c, i, s)
        _references(c, i, s)
        _limits(c, i, s, toks)
        _acronyms(c, i, s, full_text, defined)
        _vague(c, i, s)
        if i == 0:
            _opening_pronoun(c, s, full_text)
    return [a for a in c.found if a.span.lower() not in defined]


def elicit(text: str, defined_terms: set[str] | None = None) -> ElicitationResult:
    sentences = split_sentences(text)
    result = ElicitationResult(sentences=sentences)
    result.ambiguities = detect_ambiguities(sentences, defined_terms)
    result.concepts = propose_concepts(sentences)
    by_source = {c.source: c for c in result.concepts}
    for a in result.ambiguities:
        concept = by_source.get(f"sentence:{a.sentence_index}")
        if concept and a.question not in concept.open_questions:
            concept.open_questions.append(a.question)
    return result


__all__ = ["NAME", "elicit", "detect_ambiguities"]
