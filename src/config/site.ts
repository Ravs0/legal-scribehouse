/**
 * Single source of truth for brand details: change them here and they change everywhere.
 */
export const SITE = {
  name: 'Obiters',
  descriptor: 'Trade Counsel',
  tagline: 'Clear passage into Southeast Asia.',
  description:
    'Export legal advisory for small businesses selling into Southeast Asia: market-entry structure, contracts, customs and FTAs, product registration, trademarks and disputes.',
  // TODO: confirm the mailbox exists and replace the placeholder phone number before launch.
  email: 'hello@obiters.com',
  phone: '+65 0000 0000',
  city: 'Singapore',
} as const;

export const SITE_TITLE = `${SITE.name} · ${SITE.descriptor}`;
