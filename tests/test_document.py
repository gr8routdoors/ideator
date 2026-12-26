import unittest

from idea import document
from idea.frontmatter import SchemaError

from tests.helpers import fixture, grammar_blocks, make_idea

# A file using every production of G§9.
EVERY = make_idea(
    release=2,
    id="IDEA-002",
    title="Everything",
    forked_from="Q-7 in IDEA-001",
    problem="First line.\n\n\\## not a heading\n\\\\starts with a backslash",
    R=[
        "R-1 — Must finish.\n`stated` · Devon · 2026-12-13\n*priority:* should · 2026-12-14 · Softer than thought.\n*priority:* must · 2026-12-15 · Hard after all."
    ],
    A=["A-2 — Something assumed.\n`assumed` · - · 2026-12-13"],
    Q=[
        "Q-1 — An open question?\n`imported` · docs/x.md, section 2 · 2026-12-13\n*forked to:* IDEA-003",
        "Q-3 — Reopened?\n*answered by:* I-1\n*reopened:* 2026-12-14 · answer now Q-9 in IDEA-001",
    ],
    Qr=["Q-2 — Answered?\n*answered by:* CN-1 in IDEA-001"],
    O=[
        "O-1 — An option.\n`derived` · from Q-1, R-1 in IDEA-001 · 2026-12-13\n*addresses:* Q-1, IDEA-002\n*meets:* R-1\n*fails:* R-2 in IDEA-001"
    ],
    I=[
        "I-1 — Learned.\n`discovered` · src/x.py · 2026-12-13\nBody line one.\n\n\\*looks like a tail line*\n\\**R-9 — not an entry**\n\\*(none yet)*\n*rests on:* A-2\n*supports:* CN-1\n*narrows:* Q-1\n*contradicts:* A-2 in IDEA-001\n*mitigates:* RK-1",
        "I-2 — Set aside.\n*set aside:* 2026-12-14 · killed by CN-1",
        "I-3 — Superseded.\n*set aside:* 2026-12-14 · superseded by I-1",
    ],
    CN=["CN-1 — Decided.\n*kills:* I-2\n*confirmed by:* Devon · 2026-12-14"],
    RK=[
        "RK-1 — Could go wrong.\n*threatens:* CN-1, Q-2 in IDEA-001\n*state:* mitigated · 2026-12-14 · Fixed\n*state:* accepted · 2026-12-15 · Devon · We live with it"
    ],
    D=["D-1 — Gone.\n`assumed` · - · 2026-12-13\nInvalidated: it was wrong."],
    resolution=[
        "2026-12-14 · resolved · Done",
        "2026-12-14 · left open · Q-1 (forked to IDEA-003), Q-3",
        "2026-12-14 · risks not closed · RK-1 (accepted), RK-2 in IDEA-001 (open)",
        "2026-12-14 · fails a must · CN-1 fails R-1",
        "2026-12-15 · restored",
        "2026-12-15 · abandoned · Lost interest",
        "2026-12-15 · restored",
        "2026-12-15 · superseded by IDEA-004 · Newer thinking",
    ],
    history=[
        ("A-1", "D-1", "invalidated", "Wrong."),
        ("Q-4", "I-1", "pruned", "A pruned question with a \\| pipe?"),
        ("RK-2", "-", "closed", 'No longer relevant. (was: "Old risk")'),
        ("RK-3", "I-1", "happened", 'It happened. (was: "Another risk")'),
        ("I-4", "I-1", "merged", 'Same. (was: "Dup")'),
    ],
)


class ParseRenderTest(unittest.TestCase):
    def test_every_production_round_trips(self):
        idea = document.parse(EVERY)
        self.assertEqual(document.render(idea), EVERY)
        self.assertEqual(str(idea.forked_from), "Q-7 in IDEA-001")
        self.assertEqual(idea.problem, ["First line.", "", "## not a heading", "\\starts with a backslash"])
        i1 = idea.entry("I-1")
        self.assertEqual(
            i1.body, ["Body line one.", "", "*looks like a tail line*", "**R-9 — not an entry**", "*(none yet)*"]
        )
        self.assertEqual(
            [t.name if isinstance(t, document.Link) else t.kind for t in i1.tail],
            ["rests on", "supports", "narrows", "contradicts", "mitigates"],
        )
        self.assertEqual(idea.history[1].note, "A pruned question with a | pipe?")
        self.assertEqual(idea.entry("Q-2").resolved, True)
        self.assertEqual(len(idea.resolution), 8)

    def test_example_day3_round_trips(self):
        text = fixture("example-day3.md")
        self.assertEqual(document.render(document.parse(text)), text)

    def test_fixtures_equal_grammar_example(self):
        blocks = grammar_blocks()
        self.assertEqual(fixture("example-day3.md"), blocks[0])
        self.assertEqual(fixture("example-day3-report.md"), blocks[1])

    def test_escaping_round_trips(self):
        idea = document.parse(make_idea())
        tricky = [
            "\\x",
            "*x*",
            "# h",
            "## Requirements",
            "| a |",
            "*(none yet)*",
            "**Q-1 — q?**",
            "*rests on:* A-1",
            "plain",
        ]
        idea.problem = list(tricky)
        e = document.Entry("A-1", "a", document.Provenance("assumed", date="2026-12-13"), body=list(tricky))
        idea.add_entry(e)
        again = document.parse(document.render(idea))
        self.assertEqual(again.problem, tricky)
        self.assertEqual(again.entry("A-1").body, tricky)
        self.assertEqual(document.render(again), document.render(idea))

    def test_tail_lines_keep_order(self):
        text = make_idea(
            CN=["CN-1 — c\n*confirmed by:* A · 2026-12-13\n*rests on:* R-1\n*confirmed by:* B · 2026-12-14"],
            R=["R-1 — r"],
        )
        idea = document.parse(text)
        self.assertEqual(
            [t.render() for t in idea.entry("CN-1").tail],
            ["*confirmed by:* A · 2026-12-13", "*rests on:* R-1", "*confirmed by:* B · 2026-12-14"],
        )
        self.assertEqual(document.render(idea), text)

    def errors(self, text: str) -> str:
        with self.assertRaises(SchemaError) as cm:
            document.parse(text)
        return str(cm.exception)

    def test_structure_errors(self):
        ok = make_idea(Q=["Q-1 — q?"])
        self.assertIn("filed under", self.errors(ok.replace("**Q-1 — q?**", "**I-1 — q?**")))
        self.assertIn("expected section", self.errors(ok.replace("## Insights\n", "## Thoughts\n")))
        self.assertIn("title line", self.errors(ok.replace("# IDEA-001 — Test idea", "# IDEA-001 — Other")))
        self.assertIn(
            "provenance", self.errors(ok.replace("`stated` · Devon · 2026-12-13\n", "`said` · Devon · 2026-12-13\n", 1))
        )
        self.assertIn(
            "provenance must be",
            self.errors(ok.replace("`stated` · Devon · 2026-12-13\n", "`stated` · Dev · on · 2026-12-13\n", 1)),
        )
        self.assertIn("body text after", self.errors(make_idea(Q=["Q-1 — q?\n*narrows:* Q-1\nmore body"])))
        self.assertIn("unknown link or note", self.errors(make_idea(Q=["Q-1 — q?\n*likes:* Q-1"])))
        self.assertIn("is empty", self.errors(ok.replace("## Options\n\n*(none yet)*\n", "## Options\n\n")))
        self.assertIn("re-entry contract", self.errors(ok.replace("Reading this file", "Reading the file")))
        self.assertIn(
            "not a History row", self.errors(make_idea(history=[("A-1", "D-1", "shuffled", "x")], D=["D-1 — d"]))
        )
        self.assertIn("not a resolution line", self.errors(make_idea(resolution=["2026-12-14 · finished · x"])))
        self.assertIn("line break", self.errors(ok.rstrip("\n")))


class QueriesTest(unittest.TestCase):
    def test_example_identity(self):
        idea = document.parse(fixture("example-day3.md"))
        self.assertEqual(idea.live(), {"R-1", "R-2", "Q-1", "Q-2", "O-1", "I-1", "RK-1", "D-1"})
        self.assertEqual(idea.allocated(), idea.live() | {"A-1", "CN-1"})
        self.assertFalse(idea.is_standing("D-1"))
        self.assertTrue(idea.is_standing("Q-2"))
        self.assertFalse(idea.is_standing("A-1"))
        self.assertEqual(idea.next_number("Q"), 3)
        self.assertEqual(idea.next_number("A"), 2)
        self.assertEqual(idea.next_number("CN"), 2)
        self.assertEqual(idea.follow("CN-1"), ("Q-2", ["demoted"]))
        self.assertEqual(idea.follow("A-1"), ("D-1", ["invalidated"]))
        self.assertEqual(idea.follow("CN-9"), (None, []))
        self.assertFalse(idea.answer_stands("Q-1"))
        self.assertEqual([(a, str(b), str(c)) for a, b, c in idea.resting_on_discarded()], [("Q-2", "A-1", "D-1")])

    def test_set_aside_not_standing(self):
        idea = document.parse(EVERY)
        self.assertFalse(idea.is_standing("I-2"))
        self.assertFalse(idea.is_open_question("Q-2"))
        self.assertTrue(idea.is_open_question("Q-1"))

    def test_next_number_after_merge_prune_and_closed_risk(self):
        idea = document.parse(EVERY)
        self.assertEqual(idea.next_number("I"), 5)  # I-4 merged
        self.assertEqual(idea.next_number("Q"), 5)  # Q-4 pruned
        self.assertEqual(idea.next_number("RK"), 4)  # RK-2 closed, RK-3 happened
        self.assertEqual(idea.next_number("D"), 2)

    def test_follow_through_merge_prune_closed_happened(self):
        idea = document.parse(EVERY)
        self.assertEqual(idea.follow("I-4"), ("I-1", ["merged"]))
        self.assertEqual(idea.follow("Q-4"), ("I-1", ["pruned"]))
        self.assertEqual(idea.follow("RK-2"), ("-", ["closed"]))
        self.assertEqual(idea.follow("RK-3"), ("I-1", ["happened"]))
        self.assertEqual(idea.follow("A-1"), ("D-1", ["invalidated"]))

    def test_answer_stands_after_demotion(self):
        to_i = document.parse(
            make_idea(
                Qr=["Q-1 — q?\n*answered by:* CN-1"], I=["I-1 — c"], history=[("CN-1", "I-1", "demoted", "less sure")]
            )
        )
        self.assertTrue(to_i.answer_stands("Q-1"))
        to_q = document.parse(
            make_idea(
                Qr=["Q-1 — q?\n*answered by:* CN-1"], Q=["Q-2 — c?"], history=[("CN-1", "Q-2", "demoted", "unsure")]
            )
        )
        self.assertFalse(to_q.answer_stands("Q-1"))
        superseded = document.parse(
            make_idea(
                Qr=["Q-1 — q?\n*answered by:* I-1"],
                I=["I-1 — old\n*set aside:* 2026-12-14 · superseded by I-2", "I-2 — new\n*supersedes:* I-1"],
            )
        )
        self.assertTrue(superseded.answer_stands("Q-1"))
        killed = document.parse(
            make_idea(
                Qr=["Q-1 — q?\n*answered by:* I-1"],
                I=["I-1 — old\n*set aside:* 2026-12-14 · killed by CN-1"],
                CN=["CN-1 — c\n*kills:* I-1"],
            )
        )
        self.assertFalse(killed.answer_stands("Q-1"))

    def test_answer_in_other_idea(self):
        other = document.parse(make_idea(id="IDEA-002", CN=["CN-2 — c"]))
        idea = document.parse(make_idea(Qr=["Q-1 — q?\n*answered by:* CN-2 in IDEA-002"]))
        load = {"IDEA-002": other}.get
        self.assertTrue(idea.answer_stands("Q-1", load))
        none: dict[str, document.Idea] = {}
        self.assertFalse(idea.answer_stands("Q-1", none.get))

    def test_priority_and_risk_state(self):
        idea = document.parse(EVERY)
        self.assertEqual(idea.priority("R-1"), "must")
        idea2 = document.parse(make_idea(R=["R-1 — r", "R-2 — r\n*priority:* could · 2026-12-13 · x"]))
        self.assertEqual(idea2.priority("R-1"), "must")
        self.assertEqual(idea2.priority("R-2"), "could")
        self.assertEqual(idea.risk_state("RK-1"), "accepted")
        idea3 = document.parse(make_idea(RK=["RK-1 — r\n*threatens:* RK-1"]))
        self.assertEqual(idea3.risk_state("RK-1"), "open")

    def test_lineage_and_thrash_cuj3(self):
        idea = document.parse(
            make_idea(
                Q=["Q-9 — q?\n*rests on:* A-2"],
                D=["D-3 — a"],
                history=[("A-2", "D-3", "invalidated", "false"), ("CN-4", "Q-9", "demoted", "rested on A-2")],
            )
        )
        self.assertEqual([r.op for r in idea.lineage("Q-9")], ["demoted"])
        self.assertEqual(idea.lineage_kinds("Q-9"), {"Q", "CN"})
        self.assertEqual(idea.thrash(), 0)

    def test_thrash_promote_demote_promote(self):
        idea = document.parse(
            make_idea(
                I=["I-2 — x"],
                history=[
                    ("A-1", "I-1", "promoted", "evidence"),
                    ("I-1", "A-2", "demoted", "no"),
                    ("A-2", "I-2", "promoted", "yes"),
                ],
            )
        )
        self.assertEqual([r.old for r in idea.lineage("I-2")], ["A-1", "I-1", "A-2"])
        self.assertEqual(idea.lineage_kinds("I-2"), {"A", "I"})
        self.assertEqual(idea.thrash(), 2)

    def test_citations(self):
        idea = document.parse(EVERY)
        places = {(e.id if e else None, str(r), p) for e, r, p in idea.citations()}
        self.assertIn((None, "Q-7 in IDEA-001", "forked from"), places)
        self.assertIn(("O-1", "R-1 in IDEA-001", "derived from"), places)
        self.assertIn(("Q-3", "Q-9 in IDEA-001", "reopened"), places)
        self.assertIn(("I-2", "CN-1", "set aside"), places)
        self.assertIn((None, "RK-2", "History Old"), places)
        self.assertNotIn((None, "-", "History New"), places)
        self.assertNotIn(("O-1", "IDEA-002", "addresses"), places)

    def test_g4_queries(self):
        idea = document.parse(
            make_idea(
                release=2,
                R=["R-1 — r", "R-2 — s\n*priority:* should · 2026-12-13 · x"],
                CN=["CN-1 — c\n*fails:* R-1, R-2\n*contradicts:* I-1"],
                I=["I-1 — i", "I-2 — j\n*set aside:* 2026-12-13 · killed by D-1"],
                RK=["RK-1 — r\n*threatens:* D-1", "RK-2 — r\n*threatens:* I-1"],
                D=["D-1 — d\n*kills:* I-2"],
            )
        )
        self.assertEqual([(a, str(b)) for a, b in idea.fails_must()], [("CN-1", "R-1")])
        self.assertEqual(idea.gone_risks(), ["RK-1"])
        self.assertEqual([(a, str(b)) for a, b in idea.contradicting_pairs()], [("CN-1", "I-1")])
        self.assertEqual(idea.set_aside_by_non_standing(), [("I-2", "D-1")])


RESOLVED = make_idea(
    id="IDEA-003",
    status="resolved",
    A=["A-2 — At most once.\n*invalidated by:* 2026-12-20 · I-4 in IDEA-012"],
    O=["O-2 — Rely on dedup.\n*set aside:* 2026-12-20 · killed by I-4 in IDEA-012"],
    I=[
        "I-1 — Sent once.\n*also in:* wiki/Callbacks, Delivery · 2026-12-14\n*also in:* docs/x.md, lines 3-9 · 2026-12-15",
        "I-2 — Superseded.\n*set aside:* 2026-12-14 · superseded by I-1",
    ],
    resolution=[
        "2026-12-14 · resolved · Done",
        "2026-12-20 · invalidated · A-2 by I-4 in IDEA-012 · the vendor resends",
        "2026-12-20 · killed · O-2 by I-4 in IDEA-012 · not pursued",
        "2026-12-20 · closed · RK-1 by A-5 in IDEA-012 · no longer a concern",
    ],
    history=[("RK-1", "-", "closed", 'no longer a concern (was: "r")')],
)
ACTIVE = make_idea(
    release=2,
    id="IDEA-012",
    I=["I-4 — Resends.\n*contradicts:* A-2 in IDEA-003\n*invalidates:* A-2 in IDEA-003\n*kills:* O-2 in IDEA-003"],
)


class Release2NotationTest(unittest.TestCase):
    def test_round_trips(self):
        for text in (RESOLVED, ACTIVE):
            self.assertEqual(document.render(document.parse(text)), text)

    def test_sources(self):
        """Each address stands in the file as it is, whatever is in it."""
        for address in (
            "`docs/a b · c @ d #1.md`",
            "`pkg/__init__.py`",
            "https://en.example.org/wiki/Limit_(mathematics)*_x",
            "kb://acme/team-a/doc/42?rev=9",
            "git+ssh://git@git.corp.example:7999/finance/billing.git@release/2#docs/Größe%20%231.md",
            "https://github.com/acme/platform/blob/release%2F2/docs/api.md",
            "none · pasted by Kim",
            "none · not recorded",
        ):
            with self.subTest(address):
                text = make_idea(S=[f"S-1 — A page\n*address:* {address}\n*also at:* `old.md`\n*type:* wiki_page"])
                idea = document.parse(text)
                self.assertEqual(document.render(idea), text)
                self.assertEqual((idea.sources[0].address, idea.sources[0].also_at), (address, ["`old.md`"]))

    def test_malformed_sources(self):
        good = ["S-1 — A page", "*address:* `docs/a.md`", "*type:* wiki_page"]
        for number, line in (
            (0, "S-01 — A page"),
            (1, "*address:* docs/a.md"),
            (1, "*address:* https://x.example/a b"),
            (1, "*address:* `docs/a`b.md`"),
            (1, "*address:*"),
            (1, "*addres:* `docs/a.md`"),
            (2, "*type:*"),
            (2, "*type:* Wiki Page!"),
            (2, "*also at:* `docs/b.md`"),
        ):
            with self.subTest(line), self.assertRaises(document.SchemaError):
                document.parse(make_idea(S=["\n".join([*good[:number], line, *good[number + 1 :]])]))
        given = "*address:* https://github.com/acme/platform/blob/a/b.md · branch `a`"
        with self.assertRaises(document.SchemaError):
            document.parse(make_idea(S=["\n".join([good[0], given, good[2]])]))

    def test_also_in(self):
        i1 = document.parse(RESOLVED).entry("I-1")
        cited = i1.passages()
        self.assertEqual(
            [(*c.cited, c.date) for c in cited if c != i1.provenance.citation],
            [("wiki/Callbacks", "Delivery", None, "2026-12-14"), ("docs/x.md", "lines 3-9", None, "2026-12-15")],
        )
        for bad in ("*also in:* no passage · 2026-12-14", "*also in:* a, b · 2026-13-40", "*also in:* a, b"):
            with self.assertRaises(SchemaError):
                document.parse_tail(bad)

    def test_take_down_notation(self):
        idea = document.parse(RESOLVED)
        n = idea.entry("A-2").latest_note("invalidated by")
        assert n is not None
        self.assertEqual((n.date, str(n.ref)), ("2026-12-20", "I-4 in IDEA-012"))
        aside = idea.entry("O-2").latest_note("set aside")
        assert aside is not None
        self.assertEqual((aside.by_op, aside.by, aside.by_idea), ("killed", "I-4", "IDEA-012"))
        link = document.parse(ACTIVE).entry("I-4").links("invalidates")[0]
        self.assertEqual(str(link.refs[0]), "A-2 in IDEA-003")
        for bad in ("*invalidates:* A-2", "*invalidated by:* 2026-12-20 · I-4"):
            with self.assertRaises(SchemaError):
                document.parse_tail(bad)

    def test_standing_and_taken_down(self):
        idea = document.parse(RESOLVED)
        self.assertFalse(idea.is_standing("A-2"))
        self.assertFalse(idea.is_standing("O-2"))
        self.assertTrue(idea.taken_down("A-2"))
        self.assertTrue(idea.taken_down("O-2"))
        self.assertFalse(idea.taken_down("I-2"))
        self.assertTrue(idea.is_standing("I-1"))
        cites = {(e.id if e else None, str(r), place) for e, r, place in idea.citations()}
        self.assertIn(("A-2", "I-4 in IDEA-012", "invalidated by"), cites)
        self.assertIn(("O-2", "I-4 in IDEA-012", "set aside"), cites)
        self.assertIn(("I-2", "I-1", "set aside"), cites)

    def test_answer_taken_down(self):
        text = make_idea(
            id="IDEA-003",
            status="resolved",
            Qr=["Q-1 — a?\n*answered by:* I-2", "Q-2 — b?\n*answered by:* I-3"],
            I=[
                "I-1 — new\n*invalidated by:* 2026-12-20 · I-4 in IDEA-012",
                "I-2 — old\n*set aside:* 2026-12-14 · superseded by I-1",
                "I-3 — fine",
            ],
        )
        idea = document.parse(text)
        self.assertTrue(idea.answer_taken_down(document.Ref("I-2"), None))
        self.assertFalse(idea.answer_stands("Q-1"))
        self.assertFalse(idea.answer_taken_down(document.Ref("I-3"), None))


if __name__ == "__main__":
    unittest.main()


# ---------------------------------------------------------------- release 3: Flaws

FL_PROV = "`reviewed` · hostile reviewer · 2026-12-16"
FLAWS = make_idea(
    id="IDEA-014",
    R=["R-3 — Retries are capped at three."],
    O=["O-2 — Deliver jobs in order."],
    I=["I-9 — The diagram shows five retries."],
    FL=[
        f"FL-1 — contradiction: R-3 caps retries at three; I-9 describes five\n{FL_PROV}\n*targets:* R-3, I-9",
        f"FL-2 — unsupported: O-2 relies on the vendor guaranteeing ordering\n{FL_PROV}\nNo entry shows it.\n*targets:* O-2",
        (
            f"FL-3 — inconsistency: Two names for one queue\n{FL_PROV}\n*targets:* R-3\n"
            "*state:* accepted · 2026-12-17 · Priya · tidy later"
        ),
        (
            f"FL-5 — error: The interval is wrong\n{FL_PROV}\n*targets:* I-9\n"
            "*state:* accepted · 2026-12-17 · Priya · later\n*state:* open · 2026-12-18 · Priya · now"
        ),
        (
            f"FL-6 — gap: No rollback is described\n{FL_PROV}\n*fixed by:* 2026-12-16 · R-3 · Priya · covered\n"
            "*reopened:* 2026-12-17 · fix now D-1"
        ),
    ],
    FLf=[f"FL-4 — gap: No requirement for the window\n{FL_PROV}\n*fixed by:* 2026-12-16 · R-3 · Priya · R-3 says it"],
    D=["D-1 — Gone."],
    history=[("FL-7", "-", "rejected", 'Priya: wrong (was: "gap: x")'), ("A-1", "D-1", "invalidated", "no")],
    resolution=["2026-12-19 · flaws accepted · FL-3"],
)


class FlawFormTest(unittest.TestCase):
    def test_round_trip(self):
        idea = document.parse(FLAWS)
        self.assertEqual(document.render(idea), FLAWS)
        self.assertTrue(idea.migrated)
        types = {fl.id: fl.flaw_type for fl in idea.flaws()}
        self.assertEqual(
            types,
            {
                "FL-1": "contradiction",
                "FL-2": "unsupported",
                "FL-3": "inconsistency",
                "FL-5": "error",
                "FL-6": "gap",
                "FL-4": "gap",
            },
        )
        self.assertEqual(idea.entry("FL-2").headline, "O-2 relies on the vendor guaranteeing ordering")
        self.assertEqual(idea.entry("FL-1").provenance.source, "hostile reviewer")
        self.assertEqual([str(r) for r in idea.entry("FL-1").targets()], ["R-3", "I-9"])

    def test_states_and_fixes(self):
        idea = document.parse(FLAWS)
        self.assertEqual(idea.flaw_state(idea.entry("FL-3")), "accepted")
        self.assertEqual(idea.flaw_state(idea.entry("FL-5")), "open")
        self.assertEqual([fl.id for fl in idea.open_flaws()], ["FL-1", "FL-2", "FL-5", "FL-6"])
        fl4 = idea.entry("FL-4")
        self.assertTrue(fl4.fixed)
        self.assertEqual(str(idea.latest_fix(fl4)), "R-3")
        reopened = idea.entry("FL-6").latest_note("reopened")
        assert reopened is not None
        self.assertEqual((reopened.value, str(reopened.ref)), ("fix", "D-1"))

    def test_a_release_2_file_reads_and_renders_unchanged(self):
        text = make_idea(release=2, I=["I-1 — x\n`stated` · Devon · 2026-12-13\n*contradicts:* I-2", "I-2 — y"])
        idea = document.parse(text)
        self.assertFalse(idea.migrated)
        self.assertEqual(document.render(idea), text)
        self.assertNotIn("## Flaws", text)
        self.assertEqual(idea.legacy_conflicts(), ["I-1 contradicts I-2"])

    def test_a_migrated_file_has_no_legacy_conflicts(self):
        text = make_idea(I=["I-1 — x\n`stated` · Devon · 2026-12-13\n*contradicts:* I-2", "I-2 — y"])
        self.assertEqual(document.parse(text).legacy_conflicts(), [])

    def test_refusals(self):
        cases = [
            ("FL-1 — contradiction: R-3", "FL-1 — style: R-3", "must start with its type"),
            ("FL-1 — contradiction: R-3", "FL-1 — R-3", "must start with its type"),
            ("hostile reviewer · 2026-12-16\nNo entry", "a; b · 2026-12-16\nNo entry", "must not contain '; '"),
            ("*state:* open · 2026-12-18 · Priya · now", "*state:* mitigated · 2026-12-18 · now", "a Flaw's 'state'"),
            ("fix now D-1", "answer now D-1", "a Flaw's 'reopened'"),
            ("*fixed by:* 2026-12-16 · R-3 · Priya · R-3 says it", "*fixed by:* 2026-12-16 · R-3", "'fixed by' must"),
        ]
        for old, new, want in cases:
            with self.subTest(new=new):
                self.assertIn(old, FLAWS)
                with self.assertRaises(SchemaError) as cm:
                    document.parse(FLAWS.replace(old, new, 1))
                self.assertIn(want, str(cm.exception))

    def test_sections_in_order(self):
        text = FLAWS.replace("## Flaws", "## Flawz", 1)
        with self.assertRaises(SchemaError):
            document.parse(text)
        no_fixed = FLAWS.replace("### Fixed\n\n", "", 1)
        with self.assertRaises(SchemaError):
            document.parse(no_fixed)
