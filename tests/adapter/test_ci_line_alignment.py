# Copyright (c) 2026 Hygon Information Technology Co., Ltd.
# SPDX-License-Identifier: Apache-2.0

"""The test lanes of a line run the sglang the line is bound to.

A line is validated against one upstream tree. The L1.5 binding manifests
hash files of that tree (``tests/manifests/l15_v*.json``), the L1 gate puts
``<up-tree>/python`` ahead of the installed packages, and L2 serves from it,
so the lanes must clone exactly the ref the line card names. main moved to
v1.0.0 and the release/sglang_v1.0.0 line was cut on 2026-12-09; both
workflows kept ``SGLANG_REF: release/v0.5.22`` and the release line kept the
0.5.22 image in ``ci/ci_docker_image``: a PR or nightly run of those
branches tested another sglang than the line supports (the L1.5 preflight
stopped on "upstream binding mismatch", L2 served 1.0.0 source with the
0.5.22 plugin of the image). These tests tie the three files to the card.
"""

import json
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = (
    ".github/workflows/hcu-nightly-test.yml",
    ".github/workflows/pr-hcu-test.yml",
)


def line_card():
    path = ROOT / "ci/line_card.json"
    if not path.is_file():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


class LineAlignmentTests(unittest.TestCase):
    def setUp(self):
        card = line_card()
        if card is None:
            self.skipTest("ci/line_card.json is absent: this branch declares no upstream binding")
        self.card = card

    def test_lanes_clone_the_upstream_ref_of_the_line_card(self):
        expected = self.card["upstream_ref"]
        self.assertRegex(expected, r"^v\d+\.\d+\.\d+(\.\d+)?$", "upstream_ref of the line card must be a tag")
        for workflow in WORKFLOWS:
            text = (ROOT / workflow).read_text(encoding="utf-8")
            refs = re.findall(r"^\s*SGLANG_REF:\s*(\S+)", text, flags=re.M)
            self.assertEqual(len(refs), 1, "%s must set SGLANG_REF exactly once" % workflow)
            self.assertEqual(refs[0], expected, "%s clones another upstream than ci/line_card.json binds" % workflow)

    def test_release_lanes_run_in_the_image_of_the_line(self):
        # main is validated in the base image of its card with the wheels built from the tree; a release line
        # ships a complete image (nightly-image.yml: <ci/line_version>-latest) and its lanes test that one.
        if self.card.get("kind") != "release":
            self.skipTest("not a release line: main runs in the base image of its line card")
        version = (ROOT / "ci/line_version").read_text(encoding="utf-8").strip()
        self.assertEqual(version, self.card["host_version"], "ci/line_version and the line card disagree")
        image = (ROOT / "ci/ci_docker_image").read_text(encoding="utf-8").strip()
        tag = image.split("@", 1)[0].rsplit(":", 1)[-1]
        self.assertTrue(tag.startswith(version + "-"),
                        "ci/ci_docker_image is %r: a PR or nightly run would not test the %s image of this line"
                        % (image, version))


if __name__ == "__main__":
    unittest.main()
