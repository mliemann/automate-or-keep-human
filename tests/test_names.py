"""Keep the catalog generic: no vendor or product names, no real-looking companies."""

import re

from placement.generate import CATALOG

VENDORS = ["salesforce", "gainsight", "zendesk", "hubspot", "intercom", "totango", "jira",
           "slack", "outlook", "gmail", "freshdesk", "servicenow", "chatgpt", "openai"]


def test_no_vendor_or_tool_names_in_catalog():
    for row in CATALOG:
        text = " ".join(str(x) for x in row).lower()
        for v in VENDORS:
            assert not re.search(rf"\b{v}\b", text), (v, row[0])
