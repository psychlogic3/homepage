# psychlogic.in

The PsychLogic website: simple psychology guides (one topic, one page) plus courses and free animated lectures.
Static HTML on GitHub Pages, built by one small Python script.

## Add a new topic (the only thing you'll do often)

1. Copy `content/blog/_TEMPLATE.md` and rename it to the page address you want, e.g. `content/blog/cognitive-biases.md` → **psychlogic.in/blog/cognitive-biases/**.
2. Fill in the top block (title, description, category, …) and write the article in Markdown underneath.
3. Add its photo at the path you gave in `image:` (e.g. `assets/img/blog/cognitive-biases.jpg`, about 1600×900, under 300 KB).
4. Commit. The **Build site** GitHub Action rebuilds every page, the search, the A–Z list, the category pages and `sitemap.xml` automatically.

Categories: `clinical`, `theories`, `learning-cognition`, `development`, `social`, `relationships`, `research`, `exam-guides`.

To build on your own computer instead: `pip install markdown` then `python tools/build.py`.

The main reading library is at **psychlogic.in/blogs/**. The older **/blog/** index stays available with the same library. Articles and categories retain their existing **/blog/** URLs.

## Pictures

Every place that wants a photo shows a soft pastel box labelled **"Image: …"** until the file exists. Drop a file at the path and rebuild:

| Where | File |
|---|---|
| Homepage hero | `assets/img/home/hero.jpg` (square) |
| About section | `assets/img/home/about.jpg` |
| Course cards | `assets/img/home/course-1.jpg` through `course-6.jpg` |
| Category tiles | `assets/img/categories/<category>.jpg` (portrait 4:5) |
| Each topic | `assets/img/blog/<topic-file-name>.jpg` (landscape) |

Brand files live in `assets/img/`. The site uses `logo.png`, `icon-192.png`, `apple-touch-icon.png` and `og-image.png`.

## Courses and videos

The exam prep cards are defined in `EXAMS` in `tools/build.py`. Use the registration hub to confirm availability when updating a course. The homepage links directly to Psychology Notes and the Support Group.

Homepage video groups and playlist links are in `assets/js/videos.js`. Add a `video:` field to an article to give it a click-to-play lecture. See `content/blog/_TEMPLATE.md` for the field format.

## Layout

```
content/blog/        one file per topic (.md, or .html for hand-written pages)
tools/build.py       builds every page
assets/css/site.css  the whole look (colours and fonts at the top)
assets/js/site.js    menu, search, lecture rail, video player
assets/js/videos.js  the YouTube lecture list shown on the homepage
```

## Going live

Settings → Pages → Deploy from branch `main` / root. Custom domain `psychlogic.in` (already in `CNAME`).
If your other projects live at psychlogic.in/<repo>, put this in the user-site repo (`<username>.github.io`).
Then add the site to Google Search Console and submit `https://psychlogic.in/sitemap.xml`.
### Exam artwork and blog series

The GATE, UGC NET / JRF and CUET PG cards combine original PsychLogic illustrations with the official marks used by the relevant exam or testing body. Source artwork came from [GATE 2027](https://gate2027.iitm.ac.in/), [UGC](https://www.ugc.gov.in/Aboutus/Logo) and [NTA](https://nta.ac.in/).

The homepage’s **Start here** tab is ordered by `PL_FEATURED` in `assets/js/videos.js`. Keep its video IDs in the existing topic groups so the same videos also appear when visitors open a topic. Video cards use the thumbnail from the corresponding YouTube video when it loads.

For a story-led theory guide, give the article a `series: theory` field, a `hook:` field, and an illustrated cover with `image_alt:`. The build places it in the theory collection on **/blogs/** and keeps its own article URL under **/blog/**.

