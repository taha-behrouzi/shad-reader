#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Private OpenRouter settings for Shad Reader.

Set OPENROUTER_API_KEY in your shell environment. Do not paste API keys into
source code or commit secrets to Git.
"""

import os

OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY", "").strip()
OPENROUTER_MODEL = os.environ.get(
    "OPENROUTER_MODEL",
    "meta/muse-ember-1.1:free",
).strip()
