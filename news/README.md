# News posts

Each file in this folder named with a leading date, `YYYY-MM-DD-slug.md`,
is one post on the News page of the live site
(https://tesserae.caset.buffalo.edu/news). A file without the leading date,
such as this README, is not published. The page lists the posts newest
first, and each post has its own address, /news/<slug>, where the slug is
the file name without its leading date and without .md.

File name: `YYYY-MM-DD-short-slug.md`.

The file starts with three lines of metadata between `---` markers, then
the body in Markdown:

```
---
title: The title of the post
date: 2026-12-20
author: The Tesserae Project
---

The first paragraph.

## A heading inside the post

- a list item
- another, with a [link](https://example.org) and **bold** words
```

Supported Markdown: paragraphs separated by blank lines, headings (`##`
and `###`), bulleted lists (`- `), numbered lists (`1. `), links, bold,
italic and inline code. Raw HTML is shown as text, never rendered. A new
post appears on the site at the next front-end build and deploy.
