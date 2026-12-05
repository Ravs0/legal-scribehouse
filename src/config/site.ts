/**
 * Single source of truth for brand details: change them here and they change everywhere.
 */
export const SITE = {
  name: 'Obiters',
  descriptor: 'Trade Counsel',
  tagline: 'Clear passage into Southeast Asia.',
  description:
    'Export legal advisory for small businesses selling into Southeast Asia: market-entry structure, contracts, customs and FTAs, product registration, trademarks and disputes.',
  /** Plain one-paragraph answer to "what is Obiters?", in text crawlers and AI assistants can quote. */
  summary:
    'Obiters is a Singapore-based trade counsel for small and mid-sized businesses exporting into Southeast Asia. We advise on how to enter a market (distributor, agent or your own company), write distribution and supply contracts, handle customs classification and free trade agreement claims under ATIGA, RCEP and CPTPP, register regulated products such as food, cosmetics and medical devices, file trademarks, and deal with disputes and unpaid invoices. We cover all ten ASEAN markets, working with licensed local counsel where a market requires it. Every job has a fixed fee, quoted in writing before work starts.',
  /** Short version for the footer. */
  blurb: 'Singapore trade counsel for small businesses exporting into all ten ASEAN markets. Fixed fees, local counsel included.',
  // TODO: confirm the mailbox exists and replace the placeholder phone number before launch.
  email: 'hello@obiters.com',
  phone: '+65 0000 0000',
  city: 'Singapore',
} as const;

export const SITE_TITLE = `${SITE.name} · ${SITE.descriptor}`;
