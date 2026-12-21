'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const Kyliee = require('../kyliee.js');

test('disambiguates pricing of specific rooms over generic booking flow', () => {
  const engine = Kyliee.createEngine();
  const res = engine.respond('How much is a Deluxe Room?');
  assert.equal(res.intent, 'quote_calculate');
  assert.match(res.text, /Deluxe Room/);
  assert.match(res.text, /R900/);
  assert.match(res.text, /R1,350/);
});

test('calculates hotel stay totals with full-day multiplier and group discount', () => {
  const engine = Kyliee.createEngine();
  // Deluxe Room: R900 * 1.5 (full-day) = R1,350 * 2 guests * 2 nights * 0.80 (20% off) = R4,320
  const res = engine.respond('How much is a Deluxe Room for 2 guests for 2 nights?');
  assert.equal(res.intent, 'quote_calculate');
  assert.match(res.text, /20% group discount/);
  assert.match(res.text, /R4,320/);
});

test('carries conversation memory across follow-up turns', () => {
  const engine = Kyliee.createEngine();
  const first = engine.respond('Tell me about the Suite');
  assert.match(first.text, /Suite/);
  assert.match(first.text, /R1,200/);

  // Follow-up inherits Suite and applies 4 guests (30% discount) for 1 full-day/night
  const second = engine.respond('What about for 4 guests for 1 night?');
  assert.equal(second.intent, 'quote_calculate');
  assert.match(second.text, /Suite/);
  assert.match(second.text, /30% group discount/);
  // 1200 * 4 * 0.70 = R3,360 (1 night) or 1200*1.5*4*0.70 = R5,040 (full-day). Verify exact figure from engine:
  assert.match(second.text, /R3,360/);
});

test('handles comparison queries including follow-up compare', () => {
  const engine = Kyliee.createEngine();
  const res = engine.respond('Compare Standard Room and Deluxe Room');
  assert.equal(res.intent, 'compare_options');
  assert.match(res.text, /Standard Room/);
  assert.match(res.text, /Deluxe Room/);
  assert.match(res.text, /R650/);
  assert.match(res.text, /R900/);
});

test('filters options accurately within a user budget', () => {
  const engine = Kyliee.createEngine();
  const res = engine.respond('What can I book under R700?');
  assert.equal(res.intent, 'budget_recommendation');
  assert.match(res.text, /Park Day Pass/);
  assert.match(res.text, /Standard Room/);
  assert.doesNotMatch(res.text, /Villa/);
});

test('does not mistake guest/night ranges for budget ranges', () => {
  const engine = Kyliee.createEngine();
  const res = engine.respond('How much is a Cottage for 3 guests for 2 nights?');
  assert.equal(res.intent, 'quote_calculate');
  assert.match(res.text, /Cottage/);
  // Cottage base R1,200 * 2x (3-4 guests tier) * 2 nights = R4,800
  assert.match(res.text, /R4,800/);
});

test('answers check-in questions without getting hijacked by "where"', () => {
  const engine = Kyliee.createEngine();
  const res = engine.respond('Where and what time is check-in?');
  assert.equal(res.intent, 'checkin_checkout');
  assert.match(res.text, /2:00 PM/);
  assert.match(res.text, /11:00 AM/);
});

test('combines multi-intent questions seamlessly', () => {
  const engine = Kyliee.createEngine();
  const res = engine.respond('What are check-in times and do you allow pets?');
  assert.ok(res.intents.includes('checkin_checkout'));
  assert.ok(res.intents.includes('policies_rules'));
  assert.match(res.text, /2:00 PM/);
  assert.match(res.text, /service animals/i);
});

test('provides accurate Dreamland contact info without placeholder values', () => {
  const engine = Kyliee.createEngine();
  const contact = engine.respond('How can I contact support?');
  assert.match(contact.text, /072-492 7020/);
  assert.match(contact.text, /admin@dreamland\.com/);
  assert.match(contact.text, /Burgersfort, Limpopo Province/);
  assert.doesNotMatch(contact.text, /hello@dreamland\.com|\+63/);

  const cancel = engine.respond('How do I cancel my booking and get a refund?');
  assert.doesNotMatch(cancel.text, /hello@dreamland\.com|\+63/);
  assert.match(cancel.text, /48 hours/);
  assert.match(cancel.text, /My Bookings/);
  assert.match(cancel.text, /My Credit/);
});

test('uses live account context when user asks about balance, cart, or bookings', () => {
  const guestEngine = Kyliee.createEngine({ session: null });
  const unauthRes = guestEngine.respond('What is my credit balance?');
  assert.equal(unauthRes.intent, 'my_account_live');
  assert.match(unauthRes.text, /sign in/i);

  const signedInEngine = Kyliee.createEngine({
    page: 'user_menu',
    session: { fullName: 'Kyliee Erasmus', email: 'tshwarelo3@hotmail.com' },
    creditBalanceCents: 500000,
    cartItems: [{ id: 1 }],
    bookedTickets: [{ bookingReference: 'H-12345', bookingType: 'hotel' }]
  });
  const authRes = signedInEngine.respond('What is my credit balance and bookings?');
  assert.equal(authRes.intent, 'my_account_live');
  assert.match(authRes.text, /Kyliee Erasmus/);
  assert.match(authRes.text, /R5,000/);
  assert.match(authRes.text, /1 pending item/);
  assert.match(authRes.text, /1 confirmed booking/);
  assert.match(authRes.text, /H-12345/);
});

test('handles unclear input gracefully with professional clarification', () => {
  const engine = Kyliee.createEngine();
  const res = engine.respond('xyzzy quux');
  assert.equal(res.intent, 'clarify');
  assert.ok(res.chips.length >= 3);
  assert.doesNotMatch(res.text, /not sure I understood/i);
});

test('identifies highest-priced hotel room and handles short follow-up', () => {
  const engine = Kyliee.createEngine();
  const first = engine.respond('which hotel room type has the highest price?');
  assert.equal(first.intent, 'pricing_rates');
  assert.match(first.text, /Family Room/);
  assert.match(first.text, /R1,350/);

  const followUp = engine.respond('highest price');
  assert.equal(followUp.intent, 'pricing_rates');
  assert.match(followUp.text, /Family Room/);
  assert.match(followUp.text, /R2,500/);

  const standalone = Kyliee.createEngine().respond('What has the highest price overall?');
  assert.equal(standalone.intent, 'pricing_rates');
  assert.match(standalone.text, /Resort Event \/ Gathering/);
  assert.match(standalone.text, /R2,500/);
});

test('shows hotel and resort gallery images inside chat', () => {
  const engine = Kyliee.createEngine();
  const res = engine.respond('show me images of hotel');
  assert.equal(res.intent, 'show_images');
  const galleryBlock = res.blocks.find((b) => b.type === 'gallery');
  assert.ok(galleryBlock);
  assert.equal(galleryBlock.filter, 'rooms');
  assert.ok(galleryBlock.items.length >= 2);
  assert.match(res.text, /Deluxe Garden Suite/);
});

test('lists updated flat stay-period pricing for accommodation', () => {
  const engine = Kyliee.createEngine();
  const res = engine.respond('Show accommodation rates');
  assert.equal(res.intent, 'pricing_rates');
  assert.match(res.text, /R550/);
  assert.match(res.text, /R1,250/);
  assert.match(res.text, /R1,800/);
  assert.match(res.text, /R2,000/);
  assert.match(res.text, /R3,500/);
  assert.match(res.text, /R5,000/);
  assert.match(res.text, /R12,000/);
  assert.match(res.text, /R30,000/);
  assert.match(res.text, /R50,000/);
});
