"""Gives each numbered item of a reply a label no other item in it has.
Imported by link-refs.py, which shows the labels on screen.

The first numbered list keeps its numbers. A later list that would repeat one
gets a letter, `B1`, and a numbered list inside a numbered item gets its
parent's label with a letter, `3a`, then `3a.i` one level down.
"""

import re

# A list item: indentation, then a bullet or a number. A number inside bold,
# `**2. Title**`, still reads as a label the user answers by.
ITEM = re.compile(
    r"^( *)(?:[-*+]|(\**)(\d{1,3})([.)])(\**))\s+(\S.*)$")
# A label the reply wrote itself, `Q1` or `C3`, whose letter is taken.
OWN_LABEL = re.compile(r"\b([A-Z])\d")
# A is left for the first list, which has no letter; I and O read as digits.
LETTERS = "BCDEFGHJKLMNPQRSTUVWXYZ"
ROMAN = ("i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x")
SNIPPET = 60


def sub_label(parent, depth, n):
    """The label of the nth numbered item inside the item labelled parent."""
    if depth == 1:
        return parent + (chr(96 + n) if n <= 26 else ".%d" % n)
    return parent + "." + (ROMAN[n - 1] if n <= len(ROMAN) else str(n))


class Labeler:
    """Reads a reply's prose lines in order. The state is plain data, so a hook
    can save it between display batches."""

    def __init__(self, state=None):
        state = state or {}
        self.seen = state.get("seen", [])  # numbers shown with no letter
        self.taken = state.get("taken", [])  # letters in use
        # Open items, outermost first: indent, and for a numbered one its
        # label, depth, whether it is bold, delimiter, and how many numbered
        # items it holds.
        self.stack = state.get("stack", [])
        # The numbered list last read outside any numbered item, one for plain
        # numbers and one for bold, since bold titles often hold plain lists.
        self.current = state.get("current", {})

    def state(self):
        return {"seen": self.seen, "taken": self.taken, "stack": self.stack,
                "current": self.current}

    def reserve(self, text):
        """Keep off the letters text uses for its own labels."""
        self.taken = sorted(set(self.taken) | set(OWN_LABEL.findall(text)))

    def end_list(self):
        """Close the open items. A number that counts on from the last one still
        continues its list."""
        self.stack = []

    def _top(self, number, bold, previous):
        """The label of an item with no numbered ancestor."""
        form = "bold" if bold else "plain"
        current = self.current.get(form)
        if previous and not bold and not previous["bold"]:
            # The same markdown list, which renders by position whatever
            # numbers it was written with.
            number = current["last"] + 1
        elif not (current and number == current["last"] + 1):
            current = {"letter": ""}
        if not current["letter"] and number in self.seen:
            # Also partway through a list, when it counts onto a number that
            # an earlier list showed.
            letter = next((c for c in LETTERS if c not in self.taken), "")
            self.taken.append(letter)
            current = dict(current, letter=letter)
        self.current[form] = dict(current, last=number)
        if not current["letter"]:
            self.seen.append(number)
        return "%s%d" % (current["letter"], number)

    def relabel(self, line):
        """(line as shown, None), or with (label, item text) when the item's
        own number would be ambiguous."""
        indent_text = line[:len(line) - len(line.lstrip())]
        line_flat = indent_text.expandtabs(4) + line.lstrip()
        match = ITEM.match(line_flat)
        if match is None:
            # A paragraph at the margin ends the list.
            if line.strip() and not indent_text:
                self.end_list()
            return line, None
        indent, stars, written, delim, _, text = match.groups()
        if len(indent) >= 4 and not self.stack:
            # With no item open to hold it, markdown reads this as code.
            return line, None
        popped = None
        while self.stack and self.stack[-1]["indent"] >= len(indent):
            popped = self.stack.pop()
        if written is None:
            self.stack.append({"indent": len(indent)})
            return line, None
        bold = bool(stars)
        parent = next((i for i in reversed(self.stack) if "label" in i), None)
        if parent:
            depth = parent["depth"] + 1
            parent["children"] += 1
            label = sub_label(parent["label"], depth, parent["children"])
        else:
            depth = 0
            # Markdown starts a new list when the delimiter changes, so `1)`
            # after `1.` is a second 1 on screen.
            previous = popped if (popped and popped.get("depth") == 0
                                  and popped["delim"] == delim) else None
            label = self._top(int(written), bold, previous)
        self.stack.append({"indent": len(indent), "label": label,
                           "depth": depth, "bold": bold, "delim": delim,
                           "children": 0})
        if label.isdigit():
            return line, None
        if bold:
            # Already a paragraph, not a markdown list: only the number moves.
            shown = line_flat[:match.start(3)] + label + line_flat[match.end(3):]
        else:
            # Markdown numbers items with digits only, so a bullet carries it.
            shown = "%s- **%s%s** %s" % (indent, label, delim, text)
        plain = text.replace("*", "").strip()
        if len(plain) > SNIPPET:
            plain = plain[:SNIPPET].rstrip() + "..."
        return shown, (label, plain)
