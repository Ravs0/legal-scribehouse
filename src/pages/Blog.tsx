import { Link, useParams } from 'react-router-dom';
import { ArrowLeft, ArrowUpRight, Info } from 'lucide-react';
import '@/styles/polish-pages.css';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { CtaBand } from '@/components/site/CtaBand';
import { SectionHeading } from '@/components/site/SectionHeading';
import { BLOG_POSTS, formatBlogDate, getBlogPost, type BlogPost } from '@/lib/blog';
import NotFound from './NotFound';

const initials = (name: string) => name.split(' ').map((w) => w[0]).slice(0, 2).join('');

const Byline = ({ post }: { post: BlogPost }) => (
  <div className="flex items-center gap-3">
    <span className="type-label-md flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-tertiary-container text-tertiary-on-container" aria-hidden="true">
      {initials(post.author)}
    </span>
    <div className="min-w-0">
      <p className="type-label-lg">
        {post.author}
        {post.authorRole && <span className="font-normal text-muted-foreground">, {post.authorRole}</span>}
      </p>
      <p className="type-body-sm text-muted-foreground">
        <time dateTime={post.date}>{formatBlogDate(post.date)}</time> · {post.readingTime} min read
      </p>
    </div>
  </div>
);

const BlogCard = ({ post }: { post: BlogPost }) => (
  <Link to={`/blog/${post.slug}`} className="surface-1 card-hover group flex h-full flex-col rounded-[12px] p-2.5">
    {post.image && (
      <div className="bezel-well overflow-hidden rounded-[10px] p-1">
        <img src={post.image} alt="" loading="lazy" className="aspect-video w-full rounded-[6px] object-cover" />
      </div>
    )}
    <div className="card-shell flex-1 !px-[10px] !pb-[10px] !pt-4">
      <div className="flex items-start gap-3">
        <h2 className="type-title-lg line-clamp-3 min-w-0 flex-1">{post.title}</h2>
        <ArrowUpRight className="mt-[5px] h-4 w-4 shrink-0 text-primary-ink transition-transform duration-short4 group-hover:-translate-y-0.5 group-hover:translate-x-0.5" aria-hidden="true" />
      </div>
      <p className="card-body type-body-md line-clamp-3 text-muted-foreground">{post.summary}</p>
      <p className="card-foot type-label-sm text-muted-foreground">
        {post.author} · <time dateTime={post.date}>{formatBlogDate(post.date)}</time> · {post.readingTime} min read
      </p>
    </div>
  </Link>
);

/** /blog: every post in src/content/blog, newest first. */
export const BlogIndex = () => (
  <>
    <section className="container pg-top pb-16 md:pb-24">
      <SectionHeading as="h1" eyebrow="Blog" title="Notes from the Obiters desk." subtitle="What we're seeing in Southeast Asian trade and investment, written by the people who advise on it." />
      {BLOG_POSTS.length ? (
        <ul className="after-heading stack-gap grid sm:grid-cols-2 lg:grid-cols-3">
          {BLOG_POSTS.map((p) => (
            <li key={p.slug}>
              <BlogCard post={p} />
            </li>
          ))}
        </ul>
      ) : (
        <p className="after-heading type-body-lg text-muted-foreground">The first posts are on their way.</p>
      )}
    </section>
    <CtaBand />
  </>
);

/** /blog/:slug */
export const BlogArticle = () => {
  const { slug } = useParams();
  const post = getBlogPost(slug);
  if (!post) return <NotFound />;
  const more = BLOG_POSTS.filter((p) => p.slug !== post.slug).slice(0, 3);

  return (
    <>
      <article className="container pg-top pb-16 md:pb-24">
        <Button asChild variant="ghost" size="sm" className="-ml-3">
          <Link to="/blog"><ArrowLeft aria-hidden="true" /> All posts</Link>
        </Button>

        <header className="mx-auto mt-6 max-w-[46rem]">
          {post.tags.length > 0 && (
            <div className="flex flex-wrap gap-2">
              {post.tags.map((t) => <Badge key={t}>{t}</Badge>)}
            </div>
          )}
          <h1 className="type-display-md article-title mt-4">{post.title}</h1>
          <div className="mt-6"><Byline post={post} /></div>
          {post.summary && <p className="article-lede mt-8 border-t border-border pt-8">{post.summary}</p>}
        </header>

        {post.image && (
          <figure className="mx-auto mt-10 max-w-[64rem]">
            <img src={post.image} alt={post.imageAlt ?? ''} className="aspect-[3/2] w-full rounded-[14px] object-cover" />
            {post.imageCredit && (
              <figcaption className="type-body-sm mt-3 text-muted-foreground">
                Photo:{' '}
                {post.imageCreditUrl ? <a href={post.imageCreditUrl} target="_blank" rel="noopener noreferrer" className="underline underline-offset-2 hover:text-foreground">{post.imageCredit}</a> : post.imageCredit}
                {post.imageLicense && (
                  <>
                    {', '}
                    {post.imageLicenseUrl ? <a href={post.imageLicenseUrl} target="_blank" rel="noopener noreferrer" className="underline underline-offset-2 hover:text-foreground">{post.imageLicense}</a> : post.imageLicense}
                  </>
                )}
              </figcaption>
            )}
          </figure>
        )}

        <div className="mx-auto mt-10 max-w-[46rem] md:mt-12">
          {/* Posts are Markdown files in the repo; markdownToHtml escapes any raw HTML in them. */}
          <div className="article-prose" dangerouslySetInnerHTML={{ __html: post.html }} />
          <div className="surface-1 mt-12 flex gap-3 rounded-[12px] p-5">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-primary-ink" aria-hidden="true" />
            <p className="type-body-sm text-muted-foreground">
              This post is general commentary, current at the date of publication. It is not legal, tax or investment advice.
            </p>
          </div>
        </div>
      </article>

      {more.length > 0 && (
        <section className="container pb-16 md:pb-24">
          <SectionHeading eyebrow="Blog" title="Keep reading" />
          <ul className="after-heading stack-gap grid sm:grid-cols-2 lg:grid-cols-3">
            {more.map((p) => <li key={p.slug}><BlogCard post={p} /></li>)}
          </ul>
        </section>
      )}
      <CtaBand />
    </>
  );
};
