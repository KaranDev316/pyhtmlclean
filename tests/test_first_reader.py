"""Markup that browsers read in another way, and links made of ampersands."""

import random
import time
import unittest

from pyhtmlclean import Policy, sanitize


class OptionalEndTagTests(unittest.TestCase):
    def check(self, source, expected, policy="prose"):
        once = sanitize(source, policy)
        self.assertEqual(once, expected)
        self.assertEqual(sanitize(once, policy), once)

    def test_paragraph_in_an_item_closes_with_the_item(self):
        self.check("<ul><li><p>One<li><p>Two</ul>x", "<ul><li><p>One</p></li><li><p>Two</p></li></ul>x")
        self.check("<dl><dt><p>A<dd><p>B<dt>C</dl>", "<dl><dt><p>A</p></dt><dd><p>B</p></dd><dt>C</dt></dl>")
        self.check(
            "<table><tr><td>1<td><p>2<tr><th><p>3<td>4</table>x",
            "<table><tr><td>1</td><td><p>2</p></td></tr><tr><th><p>3</p></th><td>4</td></tr></table>x",
        )
        self.check(
            "<table><thead><tr><th><p>H<tbody><tr><td>1</table>",
            "<table><thead><tr><th><p>H</p></th></tr></thead><tbody><tr><td>1</td></tr></tbody></table>",
        )

    def test_long_lists_are_not_too_deep(self):
        self.check("<ul>" + "<li><p>x" * 200 + "</ul>", "<ul>" + "<li><p>x</p></li>" * 200 + "</ul>")
        self.check("<table>" + "<tr><td><p>x" * 200, "<table>" + "<tr><td><p>x</p></td></tr>" * 200 + "</table>")

    def test_blocks_close_a_paragraph(self):
        policy = Policy(elements=["p", "figure", "details", "option", "optgroup", "select"])
        self.check("<p>a<figure>b", "<p>a</p><figure>b</figure>", policy)
        self.check("<p>a<details>b", "<p>a</p><details>b</details>", policy)
        self.check(
            "<select><optgroup><option>a<option>b<optgroup><option>c</select>",
            "<select><optgroup><option>a</option><option>b</option></optgroup>"
            "<optgroup><option>c</option></optgroup></select>",
            policy,
        )

    def test_nested_lists_stay_nested(self):
        self.check(
            "<ul><li><p>A<ul><li>B<li>C</ul><li>D</ul>",
            "<ul><li><p>A</p><ul><li>B</li><li>C</li></ul></li><li>D</li></ul>",
        )

    def test_random_markup_is_stable_on_the_second_pass(self):
        rng = random.Random(1224)
        names = "p li ul dt dd dl table thead tbody tr td th div b a h2 hr br span option caption pre".split()
        policy = Policy(elements=names)
        for _ in range(3000):
            source = "".join(rng.choice(["<", "</", "<", "x<"]) + rng.choice(names) + ">" for _ in range(rng.randint(1, 25)))
            once = sanitize(source, policy)
            self.assertEqual(sanitize(once, policy), once, source)


class TokenTests(unittest.TestCase):
    def test_quote_in_a_doctype_ends_at_the_tag(self):
        for doctype in ('<!DOCTYPE html ">', "<!DOCTYPE html PUBLIC 'a>", '<!DOCTYPE html SYSTEM "a">'):
            with self.subTest(doctype=doctype):
                self.assertEqual(sanitize(doctype + '<p>hi</p>"\'>'), "<p>hi</p>\"'&gt;")


class AttributeTests(unittest.TestCase):
    def test_absolute_links_need_two_slashes(self):
        # On an https page a browser reads "https:logout" as the relative link "logout".
        policy = Policy(elements=["a"], attributes={"a": ["href"]}, allow_relative_urls=False)
        for url in ("https:logout", "https:/logout", "HTTP:logout", "https:", "https:?q"):
            with self.subTest(url=url):
                self.assertEqual(sanitize('<a href="' + url + '">x</a>', policy), "<a>x</a>")
        for url in ("https://a.example/", "HTTP://a.example/", "mailto:a@b.example", "tel:1"):
            with self.subTest(url=url):
                self.assertEqual(sanitize('<a href="' + url + '">x</a>', policy), '<a href="' + url + '">x</a>')

    def test_style_with_deeply_nested_references_is_stable(self):
        policy = Policy(
            elements=["p"], attributes={"p": ["style"]}, allow_inline_styles=True, css_properties=["font-family"]
        )
        for depth in range(12):
            for name in ("lt;", "quot;", "amp;"):
                with self.subTest(depth=depth, name=name):
                    source = "<p style=\"font-family:'&" + "amp;" * depth + name + "'\">x</p>"
                    once = sanitize(source, policy)
                    self.assertEqual(sanitize(once, policy), once)

    def test_link_full_of_ampersands_is_fast(self):
        for text in ("&" * 50000, "&amp;" * 10000, "&a" * 25000, "&notit" * 8000):
            with self.subTest(text=text[:6]):
                start = time.process_time()
                sanitize('<a href="' + text + '">x</a>')
                self.assertLess(time.process_time() - start, 1.5)


if __name__ == "__main__":
    unittest.main()
