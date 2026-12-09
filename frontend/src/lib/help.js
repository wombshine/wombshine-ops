// Help opens the handbook wiki page for the job on screen (routes as published at /handbook).
const WORK = '/handbook/the-work/'
const PAGES = {
  home: WORK + '8-the-monday-check',
  delivery: WORK + '2-a-delivery-arrives',
  mix: WORK + '3-mixing-a-batch-of-nutrient-powder',
  'order-truffles': WORK + '4-sending-powder-and-ordering-truffles',
  'truffles-arrived': WORK + '5-truffles-arrive-and-asking-for-more',
  pack: WORK + '6-assembling-boxes',
  posted: WORK + '7-posting-an-order',
  need: WORK + '1-from-a-forecast-to-the-shopping-list',
  market: '/handbook/reference/9-keeping-stock-true',
  count: '/handbook/reference/9-keeping-stock-true',
}

export function helpUrl(routeName) {
  return PAGES[routeName] || '/handbook'
}
