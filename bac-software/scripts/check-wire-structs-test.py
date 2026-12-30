#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Table test of check-wire-structs.py."""

import os
import runpy
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
problems = runpy.run_path(os.path.join(HERE, "check-wire-structs.py"))["problems"]

BODY = "{ int x; }"
NESTED = "{ union { int x; char y; } u; }"
SIZE = "static_assert(sizeof(struct a) == 4);"

CLEAN = [
    f"struct __packed a {BODY}; {SIZE}",
    f"struct __attribute__((packed)) a {BODY}; {SIZE}",
    f"struct __attribute__((__packed__)) a {BODY}; {SIZE}",
    f"struct __attribute__((packed, aligned(4))) a {BODY}; {SIZE}",
    f"struct a {BODY} __packed; {SIZE}",
    f"struct a {BODY} __attribute__((packed)); {SIZE}",
    f"struct a {NESTED} __packed; {SIZE}",
    f"typedef struct a {BODY} __packed a_t; {SIZE}",
    f"struct __packed a {BODY}; BUILD_ASSERT(sizeof(struct a) == 4);",
    f'struct __packed a {BODY}; _Static_assert(sizeof(struct a) == 4, "size");',
    '/* packed */ // __packed\nconst char *text = "__packed // "; int unpacked; int packed_size;',
]

FLAGGED = [
    f"struct __packed a {BODY};",
    f"struct __attribute__((__packed__)) a {BODY};",
    f"struct __attribute__((packed, aligned(4))) a {BODY};",
    f"struct a {NESTED} __packed;",
    f"struct a {BODY} __attribute__((packed));",
    f"typedef struct __packed {BODY} a_t; static_assert(sizeof(a_t) == 4);",
    f"struct {BODY} __packed b;",
    f"struct __packed a {BODY}; /* {SIZE} */",
    f"struct __packed a {BODY}; static_assert(sizeof(struct ab) == 4);",
    "#define WIRE __attribute__((packed))",
    "#pragma pack(push, 1)",
    f"__PACKED_STRUCT a {BODY}; {SIZE}",
    f"[[gnu::packed]] struct a {BODY}; {SIZE}",
    f"struct __attribute((packed)) a {BODY}; {SIZE}",
]

wrong = [source for source in CLEAN if problems(source)]
wrong += [source for source in FLAGGED if not problems(source)]
if problems("/*\n\n*/ #pragma pack(1)") != ["line 3: packed is not on a named struct"]:
    wrong.append("line number after a block comment")
for source in wrong:
    print(f"wrong verdict: {source}")
sys.exit(1 if wrong else 0)
