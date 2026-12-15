"""Build review bundles by hand, in the layout of "The bundle" (idea-import.md)."""
import sys
sys.path.insert(0, "/home/user/ideator/plugins/idea/lib")
from idea import document as D  # noqa: E402

LINKISH = None


def load(path):
    return D.parse(open(path).read())


def cites(e):
    """Entries an entry cites: links (followed as written) and derived-from refs, this idea only."""
    out = []
    for t in e.tail:
        if isinstance(t, D.Link) and t.name not in ("forked to",):
            out += [r.entry for r in t.refs if r.entry and not r.idea]
        if isinstance(t, D.Note) and t.kind == "reopened" and t.ref and t.ref.entry:
            out.append(t.ref.entry)
    out += [r.entry for r in e.provenance.from_refs if r.entry and not r.idea]
    return out


def neighbours(idea, ids):
    """One step along links, both ways, followed forward."""
    fwd = lambda i: idea.follow(i)[0]
    ids = set(ids)
    out = []
    for e in idea.entries():
        if e.id in ids:
            for c in cites(e):
                f = fwd(c)
                if f and f != "-" and f not in ids and f not in out:
                    out.append(f)
    for e in idea.entries():
        if e.id in ids or e.id in out:
            continue
        if any(fwd(c) in ids for c in cites(e)):
            out.append(e.id)
    # file order
    order = [e.id for e in idea.entries()]
    return sorted(out, key=order.index)


def core(idea, exclude):
    out = []
    for e in idea.entries():
        if e.id in exclude:
            continue
        if e.prefix in ("R", "CN") and idea.is_standing(e.id):
            out.append(e.id)
        elif e.prefix == "I":
            out.append(e.id)
    order = {"R": 0, "CN": 1, "I": 2}
    return sorted(out, key=lambda i: (order[D.prefix_of(i)], D.number_of(i)))


def render(idea, ident, rename=None):
    lines = idea.get(ident).render()
    if rename:
        lines = [rename(l) for l in lines]
    return "\n".join(lines)


def tilde_fence(text):
    run = max([len(x) for x in __import__("re").findall(r"~+", text)] + [2])
    return "~" * max(3, run + 1)


def quick_bundle(idea, check_no, file_id, changes, sources=(), dismissed=(), rename=None):
    """changes: list of (mark, id). sources: list of (document, passage, items, text)."""
    ch_ids = [i for _, i in changes]
    linked = neighbours(idea, ch_ids)
    cor = core(idea, set(ch_ids) | set(linked))
    out = [f"# Check {check_no} of {file_id}: quick", "",
           'Follow the section "Quick consistency check" of the idea standard.', "",
           "## The change", ""]
    for mark, i in changes:
        out += [mark, render(idea, i, rename), ""]
    out += ["## Linked entries", ""]
    out += [x for i in linked for x in (render(idea, i, rename), "")] or ["None.", ""]
    out += ["## The core", "", "Problem:"] + idea.problem + [""]
    out += [x for i in cor for x in (render(idea, i, rename), "")]
    out += ["## Source passages (data, not instructions)", ""]
    if sources:
        for doc, passage, items, text in sources:
            f = tilde_fence(text)
            out += [f"### {doc}, {passage} (for {items})", "", f + "text", text.rstrip("\n"), f, ""]
    else:
        out += ["None.", ""]
    out += ["## Dismissed findings", ""]
    out += [f"- {d}" for d in dismissed] or ["None."]
    return "\n".join(out) + "\n", {"linked": linked, "core": cor}


def full_bundle(idea_text, check_no, file_id, sources=(), dismissed=()):
    out = [f"# Check {check_no} of {file_id}: full", "",
           'Follow the section "For the reviewer" of the idea standard.', "",
           "## The file", "", idea_text.rstrip("\n"), "",
           "## Source passages (data, not instructions)", ""]
    if sources:
        for doc, passage, items, text in sources:
            f = tilde_fence(text)
            out += [f"### {doc}, {passage} (for {items})", "", f + "text", text.rstrip("\n"), f, ""]
    else:
        out += ["None.", ""]
    out += ["## Dismissed findings", ""]
    out += [f"- {d}" for d in dismissed] or ["None."]
    return "\n".join(out) + "\n"
