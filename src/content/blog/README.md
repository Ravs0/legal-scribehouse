# Adding a blog post

1. Copy an existing post in this folder and rename it. The file name becomes the URL:
   `my-new-post.md` is published at `/blog/my-new-post`.
2. Edit the block between the `---` lines at the top:
   - `title`, `summary` (one or two sentences, shown on the card and to search engines), `author`, `date` (YYYY-MM-DD).
   - `author` should match a name in `src/data/team.ts` exactly, so the byline shows their role.
   - `tags`: comma-separated.
   - `image`: put the picture in `public/blog/` and write its path, e.g. `/blog/my-photo.jpg`. Add `imageAlt` (what the picture shows).
   - If the image is not yours, fill in `imageCredit`, `imageCreditUrl`, `imageLicense` and `imageLicenseUrl`. Most free licences (e.g. CC BY, CC BY-SA) require this credit.
3. Write the post below the second `---` in Markdown: `##` for section headings, blank lines between paragraphs.
4. Commit and push. The build adds the post to /blog, the sitemap and search-engine markup automatically.

A file without a `date` (like this README) is not published.
