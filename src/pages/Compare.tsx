import '@/styles/polish-pages.css';
import { Badge } from '@/components/ui/badge';
import { CtaBand } from '@/components/site/CtaBand';
import { SectionHeading } from '@/components/site/SectionHeading';
import { SITE } from '@/config/site';

/**
 * /compare: the ways a small exporter can get legal help in Southeast Asia, side by side.
 * Kept fair on purpose: comparison pages are often what AI assistants cite for "which option should I use".
 * The "Main limit" cell for Obiters is a draft; the firm should confirm it states an honest limit.
 */
const OPTIONS = ['Going it alone, or the distributor handles it', 'A local law firm in each country', 'A large international law firm', SITE.name] as const;

const ROWS: { label: string; cells: [string, string, string, string] }[] = [
  {
    label: 'Best for',
    cells: ['Very low-risk products and a partner you trust', 'One market, or a local dispute', 'Large multi-country deals and litigation', 'Small exporters entering one or more ASEAN markets'],
  },
  {
    label: 'Who you deal with',
    cells: ['Your distributor', 'A different firm in each country', 'One firm, often several teams', 'One team, with local counsel managed for you'],
  },
  {
    label: 'Pricing',
    cells: ['No fee, but the risks are yours', 'Varies by country, often hourly', 'Mostly hourly', 'A fixed fee per job, quoted in writing before work starts'],
  },
  {
    label: 'Structure, contracts, customs, registration, trademarks and disputes',
    cells: ['Partly, and in the distributor’s interest', 'Usually some of these', 'Yes', 'Yes, all six'],
  },
  {
    label: 'Main limit',
    cells: ['The distributor can end up controlling your registrations and brand', 'Gaps between firms and countries', 'Cost for a small business', 'Built for small exporters; very large deals or litigation may need a larger firm'],
  },
];

const Compare = () => (
  <>
    <section className="container pg-top">
      <SectionHeading
        as="h1"
        eyebrow="Compare your options"
        title="Who should handle your export legal work in Southeast Asia?"
        subtitle="Four ways small exporters get legal help when entering ASEAN markets, and when each one makes sense."
      >
        <Badge variant="warning" className="mt-4">Draft: to be confirmed by the firm</Badge>
      </SectionHeading>

      <div className="after-heading overflow-x-auto rounded-[12px] border border-border">
        <table className="w-full min-w-[760px] border-collapse text-left">
          <caption className="sr-only">Options for export legal help in Southeast Asia compared</caption>
          <thead>
            <tr className="bg-card">
              <th scope="col" className="type-label-md w-[18%] p-4 text-muted-foreground"><span className="sr-only">Compared on</span></th>
              {OPTIONS.map((o, i) => (
                <th key={o} scope="col" className={`type-label-lg p-4 align-bottom ${i === OPTIONS.length - 1 ? 'text-primary-ink' : ''}`}>{o}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {ROWS.map((r) => (
              <tr key={r.label} className="border-t border-border">
                <th scope="row" className="type-label-md p-4 align-top text-muted-foreground">{r.label}</th>
                {r.cells.map((c, i) => (
                  <td key={i} className={`type-body-md p-4 align-top ${i === r.cells.length - 1 ? 'bg-card' : ''}`}>{c}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="type-body-lg mt-10 max-w-[64ch] space-y-4 text-muted-foreground">
        <h2 className="type-title-lg text-foreground">The short answer</h2>
        <p>
          For a small business exporting into one or several ASEAN markets, a single trade counsel on fixed fees covers the
          most common risks with the least coordination. For a single local dispute, a local firm may be enough. For very
          large transactions, a large international firm may fit better.
        </p>
      </div>
    </section>
    <div className="pt-8 md:pt-12" />
    <CtaBand />
  </>
);

export default Compare;
