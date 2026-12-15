# I Have Never Seen This Sofa Before

[![make.fun · u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![rank](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/zaww-rz/makefun-deny-everything-retriever/rank.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)
[![reward](https://make.fun/badge/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f/zaww-rz/makefun-deny-everything-retriever/reward.svg)](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)


Entry for the make.fun bounty **Deny Everything: The Golden Retriever
Sofa Cushion Contest**:
[https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f](https://make.fun/bounty/u-bryanphan-deny-everything-the-golden-retriever-sofa-a1738a9f)

## The entry

One editorial cartoon, drawn by the program itself: a golden retriever
sitting proudly in the middle of a sofa cushion that has well and
truly exploded — white fluff on the arms, the floor, his tail, his
head, and one strand still hanging from the corner of his mouth.
Half-lowered lids, eyes glancing hard to the side, chin up. Caption:
"I HAVE NEVER SEEN THIS SOFA BEFORE."

## How to run

```bash
python3 -P -s main.py
```

`main.py` is pure standard library — a tiny rasterizer (ellipses,
polygons, capsules, a 5x7 caption font) renders at 2x, box-downsamples
to 1024x1024, and writes `/output/entry.png` (well under the 1 MiB
gate) with `zlib`. No third-party packages, deterministic output.

## License

MIT — see [LICENSE](LICENSE).
