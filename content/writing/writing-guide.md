---
title: How a post on this site is put together
date: 2026-12-22
category: meta
tags: [meta]
draft: true
math: true
authors: [Pritam Ravi]
cover: /assets/branding/og-homepage-v3.png
cover_alt: The homepage headline above vertical rays of light
cover_caption: An optional cover, with its caption underneath
summary: A private reference post that exercises every long-form feature — margin notes, math, wide figures, tables, code and citations. Preview it by building with drafts turned on.
---

This post never ships: `draft: true` keeps it out of the public build. Run
`uv run --locked build.py --serve --drafts` and open it to check how a feature
renders before you use it in a real post.

## Frontmatter

Every post starts with a small YAML block. Only `title` and `date` are
required; the rest have sensible defaults.

```yaml
title: LoRA without the folklore
date: 2026-12-22
summary: One or two sentences for the archive, RSS and link previews.
authors: [Pritam Ravi, A. Collaborator]   # defaults to you
updated: 2027-01-04                       # optional, shown after the date
cover: /assets/writing/lora.jpg           # optional picture under the title
cover_alt: What the picture shows
cover_caption: Artist, title, year
math: true                                # load KaTeX for $…$ and $$…$$
toc: false                                # hide the contents sidebar
draft: true                               # keep out of the public build
```

## Margin notes

Write an ordinary Markdown footnote and it becomes a margin note on wide
screens, sitting beside the line that references it.[^margin] On phones and
narrow windows the same notes collect at the end of the post instead, so
nothing is lost.[^two]

[^margin]: Like this one. Keep margin notes short — a clarification, a source, an aside. Anything longer than a few lines belongs in the body.
[^two]: Notes can hold `code`, *emphasis* and [links](/writing/).

## Math

Inline math sits in single dollars, like the rank-$r$ update
$\Delta W = \gamma BA$ with $B \in \mathbb{R}^{d \times r}$. Display math uses
double dollars on its own lines:

$$
\mathcal{L}(\theta) = -\sum_{t=1}^{T} \log p_\theta(x_t \mid x_{<t})
$$

Dollar signs inside code are left alone: `echo $HOME`.

## Figures

An image on its own line becomes a figure, and its title becomes the caption.
Add `{.wide}` to let it break out of the text column.

![The old homepage social card](/assets/branding/og-image.png "A wide figure. The caption is the image title, written in quotes after the path."){.wide}

## Tables

| Model | Params | Decode tok/s | Peak memory |
|---|---:|---:|---:|
| Small | 1.3B | 412 | 3.1 GB |
| Medium | 7B | 118 | 15.8 GB |
| Large | 70B | 14 | 142.0 GB |

## Code

```python
def kv_bytes(n_layers, n_kv_heads, head_dim, seq_len, dtype_bytes=2):
    # K and V, for every layer and every token so far
    return 2 * n_layers * n_kv_heads * head_dim * seq_len * dtype_bytes
```

### Smaller headings

Third-level headings appear indented in the contents list. Use them sparingly;
most posts read best with a single level of sections.

> A block quote, for when someone else said it better.

The citation block below is generated for every post from its title, authors,
date and address.
