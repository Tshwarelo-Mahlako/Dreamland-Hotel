(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.KylieeConcierge = factory();
  }
}(typeof self !== 'undefined' ? self : this, function () {
  'use strict';

  var RESORT_INFO = {
    name: 'Dreamland',
    altName: 'Elsima Resort',
    location: 'Burgersfort, Limpopo Province',
    phone: '072-492 7020',
    email: 'admin@dreamland.com',
    hours: '24/7',
    checkIn: '2:00 PM',
    checkOut: '11:00 AM',
    poolHours: '7:00 AM to 9:00 PM',
    quietHours: '10:00 PM to 7:00 AM',
    cancellationNoticeHours: 48,
    voucherProviders: ['Easyload', '1ForYou', 'OTT Voucher', 'Blu Voucher', 'Kazang', 'Zapper']
  };

  var CATALOG = [
    {
      id: 'park-day-pass',
      category: 'park',
      key: 'day-pass',
      name: 'Park Day Pass',
      aliases: ['park day pass', 'day pass'],
      baseRate: 250,
      unit: 'visit',
      pricingModel: 'park',
      summary: 'Full daytime park access for visitors.'
    },
    {
      id: 'park-other',
      category: 'park',
      key: 'other',
      name: 'Custom Park Visit',
      aliases: ['other park', 'custom park'],
      baseRate: 400,
      unit: 'visit',
      pricingModel: 'park',
      summary: 'Flexible park visit arrangement.'
    },
    {
      id: 'park-picnic',
      category: 'park',
      key: 'picnic',
      name: 'Park Picnic / Gathering',
      aliases: ['picnic', 'gathering'],
      baseRate: 600,
      unit: 'visit',
      pricingModel: 'park',
      summary: 'Reserved picnic and group gathering access.'
    },
    {
      id: 'park-event',
      category: 'park',
      key: 'event',
      name: 'Park Event',
      aliases: ['park event'],
      baseRate: 1500,
      unit: 'visit',
      pricingModel: 'park',
      summary: 'Dedicated park venue setup for larger events.'
    },
    {
      id: 'resort-day-tour',
      category: 'resort',
      key: 'day-tour',
      name: 'Resort Day Tour',
      aliases: ['day tour', 'resort day tour'],
      baseRate: 450,
      unit: 'day',
      pricingModel: 'resort',
      summary: 'Daytime access to resort grounds and leisure spaces.'
    },
    {
      id: 'resort-other',
      category: 'resort',
      key: 'other',
      name: 'Custom Resort Package',
      aliases: ['other resort', 'custom resort'],
      baseRate: 750,
      unit: 'day',
      pricingModel: 'resort',
      summary: 'Tailored resort visit package.'
    },
    {
      id: 'resort-overnight',
      category: 'resort',
      key: 'overnight',
      name: 'Resort Overnight Stay',
      aliases: ['overnight stay', 'overnight package', 'resort overnight'],
      baseRate: 1100,
      unit: 'day',
      pricingModel: 'resort',
      summary: 'Overnight resort experience with full facility access.'
    },
    {
      id: 'resort-event',
      category: 'resort',
      key: 'event',
      name: 'Resort Event / Gathering',
      aliases: ['resort event', 'celebration package', 'event package'],
      baseRate: 2500,
      unit: 'day',
      pricingModel: 'resort',
      summary: 'Hosted group events, celebrations, and gatherings at the resort.'
    },
    {
      id: 'hotel-standard',
      category: 'hotel',
      key: 'standard',
      name: 'Standard Room',
      aliases: ['standard room', 'standard hotel', 'standard'],
      baseRate: 650,
      unit: '12-hour period',
      pricingModel: 'hotel',
      summary: 'Comfortable hotel room with essential amenities and complimentary Wi-Fi.'
    },
    {
      id: 'hotel-deluxe',
      category: 'hotel',
      key: 'deluxe',
      name: 'Deluxe Room',
      aliases: ['deluxe room', 'deluxe hotel', 'deluxe'],
      baseRate: 900,
      unit: '12-hour period',
      pricingModel: 'hotel',
      summary: 'Spacious hotel room with upgraded furnishings and premium comforts.'
    },
    {
      id: 'hotel-suite',
      category: 'hotel',
      key: 'suite',
      name: 'Suite',
      aliases: ['hotel suite', 'private suite', 'suite'],
      baseRate: 1200,
      unit: '12-hour period',
      pricingModel: 'hotel',
      summary: 'Elevated private suite designed for added space and luxury.'
    },
    {
      id: 'hotel-family',
      category: 'hotel',
      key: 'family',
      name: 'Family Room',
      aliases: ['family room', 'family hotel', 'family suite'],
      baseRate: 1350,
      unit: '12-hour period',
      pricingModel: 'hotel',
      summary: 'Generous layout suited to families and larger groups.'
    },
    {
      id: 'accom-room',
      category: 'accommodation',
      key: 'room',
      name: 'Accommodation Room',
      aliases: ['accommodation room', 'budget room'],
      baseRate: 650,
      unit: 'night',
      pricingModel: 'accommodation',
      summary: 'Cozy private room accommodation for restful stays.'
    },
    {
      id: 'accom-other',
      category: 'accommodation',
      key: 'other',
      name: 'Custom Accommodation',
      aliases: ['other accommodation', 'custom accommodation'],
      baseRate: 850,
      unit: 'night',
      pricingModel: 'accommodation',
      summary: 'Flexible accommodation option tailored to your group.'
    },
    {
      id: 'accom-cottage',
      category: 'accommodation',
      key: 'cottage',
      name: 'Cottage',
      aliases: ['cottage', 'resort cottage'],
      baseRate: 1200,
      unit: 'night',
      pricingModel: 'accommodation',
      summary: 'Charming standalone cottage surrounded by calm resort grounds.'
    },
    {
      id: 'accom-villa',
      category: 'accommodation',
      key: 'villa',
      name: 'Villa',
      aliases: ['villa', 'luxury villa'],
      baseRate: 2200,
      unit: 'night',
      pricingModel: 'accommodation',
      summary: 'Spacious private villa ideal for families, groups, or extended stays.'
    }
  ];

  var ACCOMMODATION_PERIOD_RATES = [
    { key: '1-day', label: '1 Day', rate: 550, aliases: ['1 day', 'per day', 'daily'] },
    { key: 'weekend', label: '1 Weekend', rate: 1250, aliases: ['1 weekend', 'weekend'] },
    { key: 'weekdays', label: '1 Weekdays (Mon-Fri)', rate: 1800, aliases: ['1 weekdays', 'weekdays', '5 weekdays', 'workweek'] },
    { key: 'week', label: '1 Week', rate: 2000, aliases: ['1 week', 'weekly', 'a week'] },
    { key: '2-weeks', label: '2 Weeks', rate: 3500, aliases: ['2 weeks', 'two weeks', 'fortnight'] },
    { key: '1-month', label: '1 Month', rate: 5000, aliases: ['1 month', 'monthly', 'a month'] },
    { key: '3-month', label: '3 Months', rate: 12000, aliases: ['3 months', '3 month', 'three months'] },
    { key: '6-month', label: '6 Months', rate: 30000, aliases: ['6 months', '6 month', 'six months'] },
    { key: '1-year', label: '1 Year', rate: 50000, aliases: ['1 year', 'yearly', 'annual', 'a year'] }
  ];

  var CATEGORY_LABELS = {
    hotel: 'Hotel',
    resort: 'Resort',
    park: 'Park',
    accommodation: 'Accommodation'
  };

  var GALLERY_ITEMS = [
    {
      category: 'rooms',
      matchCategories: ['hotel', 'accommodation'],
      title: 'Deluxe Garden Suite',
      subtitle: 'Rooms & Suites',
      caption: 'Bright, calm hotel & suite interiors crafted for deep rest.',
      imageUrl: 'https://images.unsplash.com/photo-1582719478250-c89cae4dc85b?auto=format&fit=crop&w=800&q=80'
    },
    {
      category: 'rooms',
      matchCategories: ['hotel', 'accommodation'],
      title: 'Private Villa Terrace',
      subtitle: 'Rooms & Suites',
      caption: 'Spacious suite and villa seating overlooking tranquil greenery.',
      imageUrl: 'https://images.unsplash.com/photo-1590490360182-c33d57733427?auto=format&fit=crop&w=800&q=80'
    },
    {
      category: 'pool',
      matchCategories: ['resort', 'park'],
      title: 'Infinity Poolside Escape',
      subtitle: 'Pool & Grounds',
      caption: 'Relax poolside under palm trees and open Limpopo skies.',
      imageUrl: 'https://images.unsplash.com/photo-1520250497591-112f2f40a3f4?auto=format&fit=crop&w=800&q=80'
    },
    {
      category: 'pool',
      matchCategories: ['resort', 'park'],
      title: 'Sunlit Resort Courtyard',
      subtitle: 'Pool & Grounds',
      caption: 'Lush resort gardens surrounding the main retreat.',
      imageUrl: 'https://images.unsplash.com/photo-1566073771259-6a8506099945?auto=format&fit=crop&w=800&q=80'
    },
    {
      category: 'dining',
      matchCategories: ['dining'],
      title: 'Lakeside Dining Deck',
      subtitle: 'Dining & Lounge',
      caption: 'Fresh seasonal meals and sunset refreshments.',
      imageUrl: 'https://images.unsplash.com/photo-1517248135467-4c7edcad34c4?auto=format&fit=crop&w=800&q=80'
    },
    {
      category: 'dining',
      matchCategories: ['dining'],
      title: 'Evening Lounge & Bar',
      subtitle: 'Dining & Lounge',
      caption: 'Unwind with handcrafted drinks at dusk.',
      imageUrl: 'https://images.unsplash.com/photo-1540541338287-41700207dee6?auto=format&fit=crop&w=800&q=80'
    }
  ];

  function formatZar(amount) {
    var rounded = Math.round(amount * 100) / 100;
    var isWhole = Math.abs(rounded - Math.round(rounded)) < 0.001;
    var fixed = isWhole ? String(Math.round(rounded)) : rounded.toFixed(2);
    var parts = fixed.split('.');
    parts[0] = parts[0].replace(/\B(?=(\d{3})+(?!\d))/g, ',');
    return 'R' + parts.join('.');
  }

  function normalizeText(input) {
    return String(input || '')
      .toLowerCase()
      .replace(/[\u2018\u2019]/g, "'")
      .replace(/what's/g, 'what is')
      .replace(/who's/g, 'who is')
      .replace(/where's/g, 'where is')
      .replace(/how's/g, 'how is')
      .replace(/i'm/g, 'i am')
      .replace(/i'd/g, 'i would')
      .replace(/i've/g, 'i have')
      .replace(/can't/g, 'cannot')
      .replace(/don't/g, 'do not')
      .replace(/won't/g, 'will not')
      .replace(/check\s+in|checkin/g, 'check-in')
      .replace(/check\s+out|checkout/g, 'check-out')
      .replace(/top\s+up|topup/g, 'top-up')
      .replace(/wi-fi/g, 'wifi')
      .replace(/\s+/g, ' ')
      .trim();
  }

  function hasPhrase(text, phrase) {
    var escaped = phrase.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    var pattern = new RegExp('(?:^|[^a-z0-9-])' + escaped + '(?:$|[^a-z0-9-])');
    return pattern.test(text);
  }

  function countMatches(text, phrases) {
    var hits = 0;
    for (var i = 0; i < phrases.length; i += 1) {
      if (hasPhrase(text, phrases[i])) hits += 1;
    }
    return hits;
  }

  function getHotelDiscountPercent(guests) {
    if (guests <= 1) return 0;
    if (guests === 2) return 20;
    if (guests <= 4) return 30;
    return 45;
  }

  function getGroupTier(model, guests) {
    var count = guests || 1;
    if (model === 'resort') {
      if (count <= 2) return { label: '1-2 guests', multiplier: 1 };
      if (count <= 5) return { label: '3-5 guests', multiplier: 2 };
      if (count <= 10) return { label: '6-10 guests', multiplier: 3 };
      return { label: '11+ guests', multiplier: 4 };
    }
    if (model === 'park') {
      if (count <= 5) return { label: '1-5 visitors', multiplier: 1 };
      if (count <= 15) return { label: '6-15 visitors', multiplier: 2 };
      if (count <= 30) return { label: '16-30 visitors', multiplier: 3 };
      return { label: '31+ visitors', multiplier: 4 };
    }
    if (count <= 2) return { label: '1-2 guests', multiplier: 1 };
    if (count <= 4) return { label: '3-4 guests', multiplier: 2 };
    if (count <= 8) return { label: '5-8 guests', multiplier: 3 };
    return { label: '9+ guests', multiplier: 4 };
  }

  function calculateOptionEstimate(item, opts) {
    var guests = opts.guests || 1;
    var duration = item.pricingModel === 'park' ? 1 : (opts.duration || 1);
    var period = opts.period || (duration > 1 || opts.explicitNights ? 'full-day' : 'day');

    if (item.pricingModel === 'hotel') {
      var rateMultiplier = period === 'full-day' ? 1.5 : 1;
      var unitRate = item.baseRate * rateMultiplier;
      var discount = getHotelDiscountPercent(guests);
      var periods = period === 'day' ? 1 : duration;
      var total = unitRate * guests * periods * (100 - discount) / 100;
      var periodLabel = period === 'full-day' ? 'Full Day (24h)' : (period === 'night' ? '12-Hour Night' : '12-Hour Day');
      return {
        item: item,
        guests: guests,
        duration: periods,
        period: period,
        periodLabel: periodLabel,
        unitRate: unitRate,
        discountPercent: discount,
        multiplier: null,
        tierLabel: null,
        total: total
      };
    }

    var tier = getGroupTier(item.pricingModel, guests);
    var pkgTotal = item.baseRate * tier.multiplier * duration;
    return {
      item: item,
      guests: guests,
      duration: duration,
      period: null,
      periodLabel: null,
      unitRate: item.baseRate,
      discountPercent: 0,
      multiplier: tier.multiplier,
      tierLabel: tier.label,
      total: pkgTotal
    };
  }

  function findCatalogMatches(text) {
    var matches = [];
    for (var i = 0; i < CATALOG.length; i += 1) {
      var item = CATALOG[i];
      var bestScore = 0;
      for (var j = 0; j < item.aliases.length; j += 1) {
        var alias = item.aliases[j];
        if (hasPhrase(text, alias)) {
          bestScore = Math.max(bestScore, alias.length + 10);
        }
      }
      if (bestScore > 0) {
        matches.push({ item: item, score: bestScore });
      }
    }
    matches.sort(function (a, b) { return b.score - a.score; });

    // Disambiguate generic 'room' if 'hotel' or 'accommodation' is explicitly mentioned
    var unique = [];
    var seenIds = {};
    for (var k = 0; k < matches.length; k += 1) {
      var entry = matches[k];
      if (!seenIds[entry.item.id]) {
        seenIds[entry.item.id] = true;
        unique.push(entry.item);
      }
    }
    return unique;
  }

  function extractEntities(text) {
    var entities = {
      categories: [],
      items: findCatalogMatches(text),
      guests: null,
      duration: null,
      period: null,
      budgetMax: null,
      budgetMin: null,
      qualifier: null
    };

    var categories = ['hotel', 'resort', 'park', 'accommodation'];
    for (var i = 0; i < categories.length; i += 1) {
      if (hasPhrase(text, categories[i]) || hasPhrase(text, categories[i] + 's')) {
        entities.categories.push(categories[i]);
      }
    }
    // Check item categories if none explicitly mentioned
    if (entities.categories.length === 0 && entities.items.length > 0) {
      entities.categories.push(entities.items[0].category);
    }

    // Parse guest count
    var guestMatch = text.match(/(\d+)\s*(?:guests?|people|persons|adults?|visitors?)/);
    if (guestMatch) {
      entities.guests = Math.max(1, parseInt(guestMatch[1], 10));
    } else if (hasPhrase(text, 'couple') || hasPhrase(text, 'two of us')) {
      entities.guests = 2;
    } else if (hasPhrase(text, 'solo') || hasPhrase(text, 'just me') || hasPhrase(text, 'myself')) {
      entities.guests = 1;
    }

    // Parse duration
    var durationMatch = text.match(/(\d+)\s*(?:nights?|days?|visits?)/);
    if (durationMatch) {
      entities.duration = Math.max(1, parseInt(durationMatch[1], 10));
      entities.explicitNights = /nights?/.test(durationMatch[0]);
    } else if (hasPhrase(text, 'weekend')) {
      entities.duration = 2;
      entities.explicitNights = true;
    }

    // Parse booking period
    if (hasPhrase(text, 'full-day') || hasPhrase(text, 'full day') || hasPhrase(text, '24 hours') || hasPhrase(text, '24h')) {
      entities.period = 'full-day';
    } else if (hasPhrase(text, 'overnight') || hasPhrase(text, 'night')) {
      entities.period = entities.duration && entities.duration > 1 ? 'full-day' : 'night';
    } else if (hasPhrase(text, 'daytime') || hasPhrase(text, 'day rate') || hasPhrase(text, 'for the day')) {
      entities.period = 'day';
    }

    // Parse budget range or cap (ignore small numbers followed by guests/nights/days)
    var rangeMatch = text.match(/r?\s*([\d,]+)\s*(?:to|-|and)\s*r?\s*([\d,]+)(?!\s*(?:guests?|people|persons|adults?|visitors?|nights?|days?))/);
    if (rangeMatch && (hasPhrase(text, 'budget') || hasPhrase(text, 'between') || hasPhrase(text, 'from'))) {
      var bMin = parseInt(rangeMatch[1].replace(/,/g, ''), 10);
      var bMax = parseInt(rangeMatch[2].replace(/,/g, ''), 10);
      if (bMax >= 50) {
        entities.budgetMin = Math.min(bMin, bMax);
        entities.budgetMax = Math.max(bMin, bMax);
      }
    } else {
      var capMatch = text.match(/(?:under|below|less than|max|maximum|within|budget(?: of| is)?|around|have|afford)\s*r?\s*([\d,]+)(?!\s*(?:guests?|people|persons|adults?|visitors?|nights?|days?))/);
      if (capMatch) {
        var capVal = parseInt(capMatch[1].replace(/,/g, ''), 10);
        if (capVal >= 50) {
          entities.budgetMax = capVal;
        }
      }
    }

    if (hasPhrase(text, 'cheapest') || hasPhrase(text, 'lowest') || hasPhrase(text, 'most affordable') || hasPhrase(text, 'least expensive') || hasPhrase(text, 'inexpensive')) {
      entities.qualifier = 'cheapest';
    } else if (
      hasPhrase(text, 'highest') || hasPhrase(text, 'most expensive') || hasPhrase(text, 'priciest') ||
      hasPhrase(text, 'costliest') || hasPhrase(text, 'top price') || hasPhrase(text, 'max price') ||
      hasPhrase(text, 'maximum price') || hasPhrase(text, 'luxury') || hasPhrase(text, 'best room') ||
      hasPhrase(text, 'premium')
    ) {
      entities.qualifier = 'highest';
    } else if (hasPhrase(text, 'compare') || hasPhrase(text, 'difference') || hasPhrase(text, 'versus') || hasPhrase(text, 'vs')) {
      entities.qualifier = 'compare';
    } else if (hasPhrase(text, 'discount') || hasPhrase(text, 'discounts') || hasPhrase(text, 'group rate')) {
      entities.qualifier = 'discount';
    }

    return entities;
  }

  function scoreIntents(text, entities, state) {
    var scores = {
      greeting: 0,
      identity: 0,
      quote_calculate: 0,
      budget_recommendation: 0,
      compare_options: 0,
      pricing_rates: 0,
      booking_process: 0,
      cancellation_refund: 0,
      checkin_checkout: 0,
      amenities: 0,
      show_images: 0,
      payment_credit: 0,
      account_profile: 0,
      transactions: 0,
      my_account_live: 0,
      location_directions: 0,
      contact_support: 0,
      policies_rules: 0,
      special_requests: 0,
      transport: 0,
      nearby: 0,
      admin_help: 0,
      gratitude: 0,
      farewell: 0
    };

    scores.greeting += countMatches(text, ['hello', 'hi', 'hey', 'greetings', 'good morning', 'good afternoon', 'good evening']) * 4;
    scores.identity += countMatches(text, ['who are you', 'what are you', 'your name', 'about kyliee', 'who is kyliee']) * 6;
    if (hasPhrase(text, 'kyliee') && text.split(' ').length <= 3) scores.identity += 4;

    scores.gratitude += countMatches(text, ['thank you', 'thanks', 'appreciate', 'that helps', 'helpful']) * 4;
    scores.farewell += countMatches(text, ['bye', 'goodbye', 'see you', 'farewell', 'take care']) * 5;

    // Pricing, calculation, comparison, budget
    var hasPriceSignals = countMatches(text, ['price', 'prices', 'pricing', 'cost', 'costs', 'rate', 'rates', 'how much', 'fee', 'fees', 'tariff', 'quote', 'estimate', 'calculate', 'total']);
    scores.pricing_rates += hasPriceSignals * 5;

    if (entities.qualifier === 'cheapest' || entities.qualifier === 'highest' || entities.qualifier === 'discount') {
      scores.pricing_rates += 6;
    }

    // Images / photos / gallery
    var hasImageSignals = countMatches(text, ['image', 'images', 'photo', 'photos', 'picture', 'pictures', 'pic', 'pics', 'gallery', 'look like', 'looks like', 'visual', 'preview']);
    if (hasImageSignals > 0) {
      scores.show_images += hasImageSignals * 10;
    }

    if (entities.items.length > 0 && (hasPriceSignals > 0 || entities.guests || entities.duration || entities.period)) {
      scores.quote_calculate += 9;
    } else if (state.lastItem && (entities.guests || entities.duration || entities.period || hasPhrase(text, 'what about') || hasPhrase(text, 'how about'))) {
      scores.quote_calculate += 8;
    }

    if (entities.budgetMax !== null || entities.budgetMin !== null || hasPhrase(text, 'what can i afford') || hasPhrase(text, 'within my budget')) {
      scores.budget_recommendation += 11;
    }

    if (entities.qualifier === 'compare' || (entities.items.length >= 2) || (entities.items.length === 1 && state.lastItem && entities.qualifier === 'compare')) {
      scores.compare_options += 10;
    }

    // Live user account data queries
    scores.my_account_live += countMatches(text, [
      'my balance', 'my credit balance', 'how much credit do i have', 'check my credit',
      'my cart', 'in my cart', 'my bookings', 'my tickets', 'my reservation', 'my reservations',
      'am i signed in', 'who am i signed in as', 'my account status', 'do i have any bookings'
    ]) * 8;
    if (hasPhrase(text, 'my') && countMatches(text, ['credit', 'balance', 'cart', 'bookings', 'tickets']) > 0) {
      scores.my_account_live += 5;
    }

    // Cancellations and refunds
    scores.cancellation_refund += countMatches(text, ['cancel', 'cancellation', 'refund', 'refunds', 'money back', 'modify booking', 'change booking', 'reschedule']) * 6;

    // Booking process & availability
    scores.booking_process += countMatches(text, ['how to book', 'how do i book', 'booking process', 'make a booking', 'make a reservation', 'reserve', 'availability', 'available dates', 'add to cart', 'book a stay', 'book it']) * 6;
    if (countMatches(text, ['book', 'booking', 'bookings', 'reservation', 'reservations']) > 0 && hasPriceSignals === 0 && scores.cancellation_refund === 0 && scores.my_account_live === 0) {
      scores.booking_process += 4;
    }
    if (entities.items.length > 0 && scores.pricing_rates === 0 && scores.quote_calculate === 0 && scores.compare_options === 0 && scores.show_images === 0) {
      scores.quote_calculate += 5;
    }

    // Check-in / check-out
    scores.checkin_checkout += countMatches(text, ['check-in', 'check-out', 'arrival', 'departure', 'early check-in', 'late check-out', 'luggage', 'what time']) * 6;

    // Amenities
    scores.amenities += countMatches(text, ['amenity', 'amenities', 'pool', 'swimming', 'wifi', 'internet', 'restaurant', 'food', 'dining', 'breakfast', 'spa', 'massage', 'gym', 'fitness', 'parking', 'facilities', 'garden', 'gardens']) * 5;

    // Payments & vouchers
    scores.payment_credit += countMatches(text, ['payment', 'pay', 'credit', 'recharge', 'top-up', 'voucher', 'pin', 'easyload', '1foryou', 'ott', 'bluvoucher', 'blu voucher', 'kazang', 'zapper']) * 5;

    // Account, login, password reset, registration
    scores.account_profile += countMatches(text, ['account', 'profile', 'login', 'sign in', 'sign-in', 'password', 'forgot', 'reset', 'register', 'sign up', 'verification code', 'verify']) * 5;

    // Transactions
    scores.transactions += countMatches(text, ['transaction', 'transactions', 'history', 'receipt', 'invoice', 'statement']) * 6;

    // Location & directions
    scores.location_directions += countMatches(text, ['location', 'address', 'located', 'directions', 'map', 'burgersfort', 'limpopo', 'how to get there', 'find dreamland', 'where are you', 'where is dreamland']) * 6;
    if (hasPhrase(text, 'where') && scores.checkin_checkout === 0 && scores.amenities === 0 && scores.transactions === 0) {
      scores.location_directions += 3;
    }

    // Contact & support
    scores.contact_support += countMatches(text, ['contact', 'phone', 'call', 'email', 'support', 'front desk', 'reach', 'number', 'hours', 'open 24']) * 5;

    // Policies & rules
    scores.policies_rules += countMatches(text, ['policy', 'policies', 'rule', 'rules', 'terms', 'pet', 'pets', 'dog', 'cat', 'animal', 'smoke', 'smoking', 'quiet hours', 'noise']) * 6;

    // Special requests & events
    scores.special_requests += countMatches(text, ['special request', 'occasion', 'birthday', 'anniversary', 'celebration', 'wedding', 'conference', 'corporate']) * 6;

    // Transport
    scores.transport += countMatches(text, ['transport', 'transportation', 'airport', 'shuttle', 'transfer', 'taxi', 'car', 'bus', 'travel']) * 6;

    // Nearby attractions
    scores.nearby += countMatches(text, ['nearby', 'attraction', 'attractions', 'things to do', 'around', 'local area', 'sightseeing', 'tour']) * 6;

    // Admin help
    scores.admin_help += countMatches(text, ['admin', 'overview', 'manage users', 'disable user', 'ticket status', 'pending tickets', 'credit user', 'console']) * 5;

    return scores;
  }

  function rankIntents(scores) {
    var ranked = [];
    var keys = Object.keys(scores);
    for (var i = 0; i < keys.length; i += 1) {
      if (scores[keys[i]] > 0) {
        ranked.push({ intent: keys[i], score: scores[keys[i]] });
      }
    }
    ranked.sort(function (a, b) { return b.score - a.score; });
    return ranked;
  }

  function renderBlocksToText(blocks) {
    var parts = [];
    for (var i = 0; i < blocks.length; i += 1) {
      var b = blocks[i];
      if (b.type === 'p') {
        parts.push(b.text.replace(/\*\*/g, ''));
      } else if (b.type === 'ul') {
        var lines = [];
        for (var j = 0; j < b.items.length; j += 1) {
          lines.push('- ' + b.items[j].replace(/\*\*/g, ''));
        }
        parts.push(lines.join('\n'));
      } else if (b.type === 'gallery') {
        var photos = [];
        for (var g = 0; g < b.items.length; g += 1) {
          photos.push('- ' + b.items[g].title + ': ' + b.items[g].caption);
        }
        parts.push(photos.join('\n'));
      }
    }
    return parts.join('\n\n');
  }

  function createEngine(initialContext) {
    var state = {
      lastIntent: null,
      lastCategory: null,
      lastItem: null,
      lastGuests: null,
      lastDuration: null,
      lastPeriod: null,
      turnCount: 0
    };

    var liveContext = initialContext || {
      page: 'user_menu',
      session: null,
      creditBalanceCents: null,
      cartItems: null,
      bookedTickets: null
    };

    function setLiveContext(nextContext) {
      if (!nextContext) return;
      var keys = Object.keys(nextContext);
      for (var i = 0; i < keys.length; i += 1) {
        liveContext[keys[i]] = nextContext[keys[i]];
      }
    }

    function buildQuoteResponse(item, entities) {
      var guests = entities.guests || state.lastGuests || 1;
      var duration = entities.duration || state.lastDuration || 1;
      var period = entities.period || state.lastPeriod || (duration > 1 || entities.explicitNights ? 'full-day' : 'day');

      var estimate = calculateOptionEstimate(item, {
        guests: guests,
        duration: duration,
        period: period,
        explicitNights: entities.explicitNights
      });

      var hasQuoteParams = Boolean(
        entities.guests || entities.duration || entities.period ||
        state.lastGuests || state.lastDuration || state.lastPeriod
      );
      state.lastItem = item;
      state.lastCategory = item.category;
      if (entities.guests) state.lastGuests = guests;
      if (entities.duration) state.lastDuration = duration;
      if (entities.period) state.lastPeriod = period;

      var blocks = [];
      if (item.pricingModel === 'hotel') {
        var header = '**' + item.name + ' (Hotel)** — ' + item.summary;
        blocks.push({ type: 'p', text: header });
        var bullets = [
          'Base rate: **' + formatZar(item.baseRate) + '** per person / 12-hour Day or Night (**' + formatZar(item.baseRate * 1.5) + '** Full Day).',
          'Group discounts: 2 guests (**20% off**), 3-4 guests (**30% off**), 5+ guests (**45% off**).'
        ];
        if (hasQuoteParams) {
          var summaryLine = 'Estimated total for **' + estimate.guests + ' guest' + (estimate.guests === 1 ? '' : 's') +
            '**, **' + estimate.periodLabel + '**, **' + estimate.duration + ' ' +
            (estimate.period === 'full-day' ? 'day' : estimate.period) + (estimate.duration === 1 ? '' : 's') +
            '**: **' + formatZar(estimate.total) + '**';
          if (estimate.discountPercent > 0) {
            summaryLine += ' (includes **' + estimate.discountPercent + '%** group discount)';
          }
          summaryLine += '.';
          bullets.push(summaryLine);
        }
        blocks.push({ type: 'ul', items: bullets });
      } else {
        blocks.push({
          type: 'p',
          text: '**' + item.name + ' (' + CATEGORY_LABELS[item.category] + ')** — ' + item.summary
        });
        var pkgBullets = [
          'Base rate: **' + formatZar(item.baseRate) + '** per ' + item.unit + ' (standard group tier).'
        ];
        if (item.pricingModel === 'park') {
          pkgBullets.push('Group scaling: 1-5 visitors (1x), 6-15 (2x), 16-30 (3x), 31+ (4x).');
        } else if (item.pricingModel === 'resort') {
          pkgBullets.push('Group scaling: 1-2 guests (1x), 3-5 (2x), 6-10 (3x), 11+ (4x), multiplied by days.');
        } else {
          pkgBullets.push('Group scaling: 1-2 guests (1x), 3-4 (2x), 5-8 (3x), 9+ (4x), multiplied by nights.');
        }
        if (hasQuoteParams) {
          pkgBullets.push(
            'Estimated total for **' + estimate.tierLabel + '** over **' + estimate.duration + ' ' + item.unit +
            (estimate.duration === 1 ? '' : 's') + '**: **' + formatZar(estimate.total) + '**.'
          );
        }
        blocks.push({ type: 'ul', items: pkgBullets });
      }

      blocks.push({
        type: 'p',
        text: 'To reserve, select **' + CATEGORY_LABELS[item.category] + '** on the Bookings page, add it to **My Cart**, and confirm payment with **My Credit**.'
      });

      return {
        blocks: blocks,
        chips: [
          { label: 'Estimate for 2 guests', message: 'How much is the ' + item.name + ' for 2 guests?' },
          { label: 'Compare options', message: 'Compare ' + item.name + ' with other ' + CATEGORY_LABELS[item.category] + ' options' },
          { label: 'How to book', message: 'How do I complete a booking?' }
        ]
      };
    }

    function buildCompareResponse(items) {
      var list = items.slice(0, 3);
      var bullets = [];
      for (var i = 0; i < list.length; i += 1) {
        var it = list[i];
        var extra = it.pricingModel === 'hotel'
          ? formatZar(it.baseRate) + ' per person / 12h (' + formatZar(it.baseRate * 1.5) + ' Full Day, group discounts up to 45%)'
          : formatZar(it.baseRate) + ' base per ' + it.unit + ' (group tier scaling applies)';
        bullets.push('**' + it.name + '** (' + CATEGORY_LABELS[it.category] + '): ' + extra + ' — ' + it.summary);
      }
      state.lastItem = list[0];
      state.lastCategory = list[0].category;
      return {
        blocks: [
          { type: 'p', text: 'Here is a side-by-side comparison of those Dreamland options:' },
          { type: 'ul', items: bullets },
          { type: 'p', text: 'Share your group size and number of nights or days if you would like me to calculate exact totals for each.' }
        ],
        chips: [
          { label: 'Estimate for 2 guests', message: 'How much is ' + list[0].name + ' for 2 guests?' },
          { label: 'Hotel discounts', message: 'How do hotel group discounts work?' }
        ]
      };
    }

    function buildBudgetResponse(entities) {
      var min = entities.budgetMin || 0;
      var max = entities.budgetMax || 1000;
      var targetCat = entities.categories[0] || null;
      var guests = entities.guests || 1;
      var duration = entities.duration || 1;

      var matches = [];
      for (var i = 0; i < CATALOG.length; i += 1) {
        var item = CATALOG[i];
        if (targetCat && item.category !== targetCat) continue;
        var est = calculateOptionEstimate(item, {
          guests: guests,
          duration: duration,
          period: entities.period || (duration > 1 ? 'full-day' : 'day'),
          explicitNights: entities.explicitNights
        });
        if (est.total >= min && est.total <= max) {
          matches.push(est);
        }
      }
      matches.sort(function (a, b) { return a.total - b.total; });

      if (matches.length === 0) {
        var lowest = CATALOG[0];
        return {
          blocks: [
            {
              type: 'p',
              text: 'No ' + (targetCat ? CATEGORY_LABELS[targetCat] + ' ' : '') + 'options fall within ' +
                (entities.budgetMin ? formatZar(min) + ' - ' + formatZar(max) : 'up to ' + formatZar(max)) +
                ' for ' + guests + ' guest' + (guests === 1 ? '' : 's') + '.'
            },
            {
              type: 'p',
              text: 'Our most affordable option overall is the **' + lowest.name + '** starting at **' + formatZar(lowest.baseRate) + '** per ' + lowest.unit + '.'
            }
          ],
          chips: [
            { label: 'All room rates', message: 'What are all your room and package rates?' },
            { label: 'Cheapest option', message: 'What is your most affordable option?' }
          ]
        };
      }

      var bullets = [];
      var limit = Math.min(5, matches.length);
      for (var j = 0; j < limit; j += 1) {
        var m = matches[j];
        bullets.push('**' + m.item.name + '** (' + CATEGORY_LABELS[m.item.category] + '): **' + formatZar(m.total) + '** — ' + m.item.summary);
      }

      state.lastItem = matches[0].item;
      state.lastCategory = matches[0].item.category;

      return {
        blocks: [
          {
            type: 'p',
            text: 'Within your budget of ' + (entities.budgetMin ? '**' + formatZar(min) + ' - ' + formatZar(max) + '**' : 'up to **' + formatZar(max) + '**') +
              ' (calculated for ' + guests + ' guest' + (guests === 1 ? '' : 's') + ', ' + duration + ' day/night):'
          },
          { type: 'ul', items: bullets }
        ],
        chips: [
          { label: 'How to book', message: 'How do I book one of these?' },
          { label: 'Top up My Credit', message: 'How do I top up my credit?' }
        ]
      };
    }

    function buildPricingOverviewResponse(entities, text) {
      var safeText = text || '';
      var cat = entities.categories[0] || null;
      if (entities.qualifier === 'discount') {
        return {
          blocks: [
            { type: 'p', text: 'Dreamland Hotel bookings automatically include multi-guest group discounts:' },
            {
              type: 'ul',
              items: [
                '1 guest: standard rate (0% discount)',
                '2 guests: **20% off**',
                '3-4 guests: **30% off**',
                '5 or more guests: **45% off**'
              ]
            },
            { type: 'p', text: 'Hotel 12-hour Day or Night rates start from **R650** per person (Standard Room), while Full-Day stays are **1.5x** the 12-hour rate.' }
          ],
          chips: [
            { label: 'Estimate 2 guests', message: 'How much is a Standard Room for 2 guests?' },
            { label: 'All hotel rooms', message: 'What are the hotel room rates?' }
          ]
        };
      }

      if (entities.qualifier === 'cheapest' || entities.qualifier === 'highest') {
        var isCheapest = entities.qualifier === 'cheapest';
        var effectiveCat = cat;
        var inheritedFromContext = false;
        if (!effectiveCat && state.lastCategory && (state.lastIntent === 'pricing_rates' || state.lastIntent === 'quote_calculate') && !hasPhrase(safeText, 'overall') && !hasPhrase(safeText, 'all')) {
          effectiveCat = state.lastCategory;
          inheritedFromContext = true;
        }

        var pool = effectiveCat
          ? CATALOG.filter(function (c) { return c.category === effectiveCat; })
          : CATALOG.slice();
        pool.sort(function (a, b) {
          return isCheapest ? a.baseRate - b.baseRate : b.baseRate - a.baseRate;
        });
        var pick = pool[0];
        state.lastItem = pick;
        state.lastCategory = pick.category;
        var label = isCheapest ? 'most affordable' : 'highest-priced';

        var blocks = [
          {
            type: 'p',
            text: (effectiveCat ? 'Within **' + CATEGORY_LABELS[effectiveCat] + '**, our ' : 'Overall, our ') +
              label + ' option is **' + pick.name + '** (' + CATEGORY_LABELS[pick.category] + ') at **' +
              formatZar(pick.baseRate) + '** base per ' + pick.unit + '.'
          }
        ];

        if (pick.pricingModel === 'hotel') {
          blocks.push({
            type: 'p',
            text: pick.summary + ' (Full-Day stays are **' + formatZar(pick.baseRate * 1.5) + '** per person before 20%-45% group discounts.)'
          });
        } else {
          blocks.push({
            type: 'p',
            text: pick.summary + ' Tell me how many guests and nights/days you have in mind for an exact total.'
          });
        }

        if (inheritedFromContext && !isCheapest) {
          var overallSorted = CATALOG.slice().sort(function (a, b) { return b.baseRate - a.baseRate; });
          var topOverall = overallSorted[0];
          if (topOverall.id !== pick.id) {
            blocks.push({
              type: 'p',
              text: 'Across all categories overall, the highest base rate is **' + topOverall.name + '** (**' +
                formatZar(topOverall.baseRate) + '** per ' + topOverall.unit + '), and for overnight stays the **Villa** is **R2,200** per night.'
            });
          }
        } else if (!effectiveCat && !isCheapest) {
          blocks.push({
            type: 'p',
            text: 'For overnight stays specifically, the **Villa** (Accommodation) is **R2,200** per night, and for Hotel rooms the **Family Room** is **R1,350** per 12-hour period.'
          });
        }

        return {
          blocks: blocks,
          chips: [
            { label: 'Calculate for 2 guests', message: 'How much is ' + pick.name + ' for 2 guests?' },
            { label: 'See all rates', message: 'Show all room and package rates' }
          ]
        };
      }

      if (cat === 'accommodation') {
        state.lastCategory = 'accommodation';
        var periodItems = ACCOMMODATION_PERIOD_RATES.map(function (p) {
          return '**' + p.label + '**: **' + formatZar(p.rate) + '** (flat rate across Room, Cottage, Villa, or Other).';
        });
        return {
          blocks: [
            { type: 'p', text: 'Here are our current **Accommodation** flat stay-period rates (regardless of guest count or unit type):' },
            { type: 'ul', items: periodItems }
          ],
          chips: [
            { label: 'How to book', message: 'How do I book?' },
            { label: 'Hotel room rates', message: 'What are the hotel room rates?' }
          ]
        };
      }

      if (cat) {
        state.lastCategory = cat;
        var catItems = CATALOG.filter(function (c) { return c.category === cat; });
        catItems.sort(function (a, b) { return a.baseRate - b.baseRate; });
        var itemsList = catItems.map(function (c) {
          return '**' + c.name + '**: **' + formatZar(c.baseRate) + '** base per ' + c.unit + ' — ' + c.summary;
        });
        var note = cat === 'hotel'
          ? 'Hotel rates are per person per 12-hour Day/Night period (Full Day = 1.5x) with 20%-45% group discounts for 2+ guests.'
          : 'Final totals adjust by group size tier and stay duration on the Bookings page.';
        return {
          blocks: [
            { type: 'p', text: 'Here are our current **' + CATEGORY_LABELS[cat] + '** rates:' },
            { type: 'ul', items: itemsList },
            { type: 'p', text: note }
          ],
          chips: [
            { label: 'Estimate a stay', message: 'How much is ' + catItems[0].name + ' for 2 guests?' },
            { label: 'How to book', message: 'How do I book?' }
          ]
        };
      }

      return {
        blocks: [
          { type: 'p', text: 'Here is an overview of Dreamland starting rates across our four booking categories:' },
          {
            type: 'ul',
            items: [
              '**Park Visits**: Day Pass from **R250**, Picnic/Gathering from **R600**, Events from **R1,500**.',
              '**Resort Packages**: Day Tour from **R450**, Overnight Stay from **R1,100**, Events from **R2,500**.',
              '**Hotel Rooms** (per person / 12h, up to 45% group discount): Standard **R650**, Deluxe **R900**, Suite **R1,200**, Family **R1,350**.',
              '**Accommodation** (flat stay-period rates): **R550**/day, **R1,250**/weekend, **R1,800**/weekdays, **R2,000**/week, **R3,500**/2 weeks, **R5,000**/month, **R12,000**/3 months, **R30,000**/6 months, **R50,000**/year.'
            ]
          },
          { type: 'p', text: 'Ask about any room, group size, or budget (for example, "Deluxe Room for 2 guests for 2 nights") and I will calculate the exact estimate.' }
        ],
        chips: [
          { label: 'Hotel rates & discounts', message: 'What are the hotel room rates?' },
          { label: 'Options under R700', message: 'What can I book under R700?' },
          { label: 'Accommodation rates', message: 'Show accommodation rates' }
        ]
      };
    }

    function buildLiveAccountResponse(text) {
      if (!liveContext || !liveContext.session) {
        return {
          blocks: [
            {
              type: 'p',
              text: 'Your live credit balance, cart, and confirmed tickets are linked to your signed-in account. Please sign in to view or manage them, and I can summarize them for you right away.'
            }
          ],
          chips: [
            { label: 'How to sign in', message: 'How do I sign in or reset my password?' },
            { label: 'Room & package rates', message: 'What are your room rates?' }
          ]
        };
      }

      var bullets = [
        'Signed in as: **' + liveContext.session.fullName + '** (' + liveContext.session.email + ').'
      ];
      if (typeof liveContext.creditBalanceCents === 'number') {
        bullets.push('**My Credit Balance**: **' + formatZar(liveContext.creditBalanceCents / 100) + '**.');
      }
      if (Array.isArray(liveContext.cartItems)) {
        bullets.push('**My Cart**: ' + liveContext.cartItems.length + ' pending item' + (liveContext.cartItems.length === 1 ? '' : 's') + ' awaiting payment.');
      }
      if (Array.isArray(liveContext.bookedTickets)) {
        bullets.push('**My Bookings**: ' + liveContext.bookedTickets.length + ' confirmed booking' + (liveContext.bookedTickets.length === 1 ? '' : 's') + '.');
        if (liveContext.bookedTickets.length > 0 && hasPhrase(text, 'bookings')) {
          var recent = liveContext.bookedTickets[0];
          bullets.push('Latest confirmed ticket: **' + (recent.bookingReference || 'Confirmed') + '** (' + (recent.bookingType || 'stay') + ').');
        }
      }

      return {
        blocks: [
          { type: 'p', text: 'Here is a live summary of your Dreamland account:' },
          { type: 'ul', items: bullets },
          { type: 'p', text: 'You can top up credit in **My Credit**, pay pending items in **My Cart**, or manage confirmed tickets in **My Bookings**.' }
        ],
        chips: [
          { label: 'Top up credit', message: 'How do I top up my credit?' },
          { label: 'Refund policy', message: 'How do cancellations and refunds work?' }
        ]
      };
    }

    function buildSingleIntentSection(intent, text, entities) {
      if (intent === 'greeting') {
        var hour = new Date().getHours();
        var greeting = hour < 12 ? 'Good morning' : hour < 18 ? 'Good afternoon' : 'Good evening';
        var namePart = liveContext && liveContext.session && liveContext.session.fullName
          ? ', ' + liveContext.session.fullName.split(' ')[0]
          : '';
        return {
          blocks: [{
            type: 'p',
            text: greeting + namePart + '. Welcome to **Dreamland** in Burgersfort. I am Kyliee, your concierge assistant. I can help you compare rooms, calculate stay estimates, check resort policies, or guide you through bookings and My Credit.'
          }],
          chips: [
            { label: 'Room & package rates', message: 'What are your room rates?' },
            { label: 'Calculate a stay', message: 'How much is a Deluxe Room for 2 guests?' },
            { label: 'Check-in & policies', message: 'What are check-in times and policies?' }
          ]
        };
      }

      if (intent === 'identity') {
        return {
          blocks: [{
            type: 'p',
            text: 'I am **Kyliee**, the Dreamland (Elsima Resort) digital concierge. I can calculate exact pricing for Hotel, Resort, Park, and Accommodation bookings, compare options, explain resort amenities and policies, and guide you with My Credit, My Cart, and My Bookings.'
          }],
          chips: [
            { label: 'Explore rates', message: 'Show all room and package rates' },
            { label: 'Amenities', message: 'What amenities do you offer?' }
          ]
        };
      }

      if (intent === 'quote_calculate') {
        var targetItem = entities.items[0] || state.lastItem;
        if (targetItem) {
          return buildQuoteResponse(targetItem, entities);
        }
        return buildPricingOverviewResponse(entities, text);
      }

      if (intent === 'compare_options') {
        var compareList = entities.items.slice();
        if (compareList.length === 1 && state.lastItem && state.lastItem.id !== compareList[0].id) {
          compareList.unshift(state.lastItem);
        }
        if (compareList.length < 2) {
          var cat = entities.categories[0] || (compareList[0] && compareList[0].category) || 'hotel';
          var catPool = CATALOG.filter(function (c) { return c.category === cat; });
          for (var ci = 0; ci < catPool.length && compareList.length < 3; ci += 1) {
            if (!compareList.some(function (existing) { return existing.id === catPool[ci].id; })) {
              compareList.push(catPool[ci]);
            }
          }
        }
        return buildCompareResponse(compareList);
      }

      if (intent === 'budget_recommendation') {
        return buildBudgetResponse(entities);
      }

      if (intent === 'pricing_rates') {
        return buildPricingOverviewResponse(entities, text);
      }

      if (intent === 'my_account_live') {
        return buildLiveAccountResponse(text);
      }

      if (intent === 'cancellation_refund') {
        return {
          blocks: [
            { type: 'p', text: 'Here is how cancellations and refunds work at Dreamland:' },
            {
              type: 'ul',
              items: [
                '**Cancellation window**: Free cancellation is available up to **48 hours** before check-in. Cancellations within 48 hours may incur a fee.',
                '**Confirmed credit bookings**: Open **My Bookings** and select the refund option on an eligible ticket to return the paid amount to your **My Credit** balance and log a refund transaction.',
                '**Unpaid cart items**: Items in **My Cart** are not yet reserved and can be removed directly at any time.'
              ]
            },
            { type: 'p', text: 'For special assistance with a booking change, please contact **' + RESORT_INFO.email + '** or call **' + RESORT_INFO.phone + '**.' }
          ],
          chips: [
            { label: 'Check-in times', message: 'What are check-in and check-out times?' },
            { label: 'Contact support', message: 'How can I contact support?' }
          ]
        };
      }

      if (intent === 'booking_process') {
        return {
          blocks: [
            { type: 'p', text: 'Completing a booking at Dreamland takes four simple steps:' },
            {
              type: 'ul',
              items: [
                'Open the **Bookings** page and choose **Hotel**, **Resort**, **Park**, or **Accommodation**.',
                'Enter your guest count, dates (or Day/Night period for Hotel), and select your room or package to preview the live price.',
                'Click **Add to Cart** (note that items in My Cart are not reserved until paid).',
                'Open **My Cart** and pay using your **My Credit** balance to confirm your booking and receive your reference and email confirmation.'
              ]
            }
          ],
          chips: [
            { label: 'Top up My Credit', message: 'How do I top up my credit?' },
            { label: 'Compare room rates', message: 'What are your room rates?' }
          ]
        };
      }

      if (intent === 'checkin_checkout') {
        if (hasPhrase(text, 'early') || hasPhrase(text, 'late')) {
          return {
            blocks: [{
              type: 'p',
              text: 'Standard check-in is **' + RESORT_INFO.checkIn + '** and check-out is **' + RESORT_INFO.checkOut + '**. Early check-in or late check-out may be arranged based on availability (additional fees may apply). Complimentary luggage storage is available if you arrive early — please contact **' + RESORT_INFO.phone + '** ahead of arrival.'
            }]
          };
        }
        return {
          blocks: [
            {
              type: 'ul',
              items: [
                '**Check-in**: **' + RESORT_INFO.checkIn + '** (complimentary luggage storage available if you arrive earlier).',
                '**Check-out**: **' + RESORT_INFO.checkOut + '**.',
                '**Hotel 12-hour stays**: Day bookings start from tomorrow onward; Night bookings can begin from today onward; Full-Day bookings cover multi-day check-in to check-out ranges.'
              ]
            }
          ]
        };
      }

      if (intent === 'show_images') {
        var filterKey = 'all';
        if (entities.categories.indexOf('hotel') !== -1 || entities.categories.indexOf('accommodation') !== -1 || hasPhrase(text, 'room') || hasPhrase(text, 'rooms') || hasPhrase(text, 'suite') || hasPhrase(text, 'villa') || hasPhrase(text, 'cottage')) {
          filterKey = 'rooms';
        } else if (hasPhrase(text, 'pool') || entities.categories.indexOf('resort') !== -1 || entities.categories.indexOf('park') !== -1 || hasPhrase(text, 'grounds')) {
          filterKey = 'pool';
        } else if (hasPhrase(text, 'dining') || hasPhrase(text, 'restaurant') || hasPhrase(text, 'lounge') || hasPhrase(text, 'food')) {
          filterKey = 'dining';
        }

        var selectedPhotos = filterKey === 'all'
          ? [GALLERY_ITEMS[0], GALLERY_ITEMS[2], GALLERY_ITEMS[4]]
          : GALLERY_ITEMS.filter(function (g) { return g.category === filterKey; });

        var headingLabel = filterKey === 'rooms'
          ? 'Rooms & Suites'
          : filterKey === 'pool'
            ? 'Pool & Resort Grounds'
            : filterKey === 'dining'
              ? 'Dining & Lounge'
              : 'Dreamland Highlights';

        return {
          blocks: [
            { type: 'p', text: 'Here are photos from our **' + headingLabel + '** gallery:' },
            { type: 'gallery', filter: filterKey, items: selectedPhotos }
          ],
          chips: [
            { label: 'Pool & Grounds photos', message: 'Show me images of the pool and resort' },
            { label: 'Dining photos', message: 'Show me images of dining' },
            { label: 'Hotel room rates', message: 'What are the hotel room rates?' }
          ]
        };
      }

      if (intent === 'amenities') {
        if (hasPhrase(text, 'pool') || hasPhrase(text, 'swimming')) {
          return {
            blocks: [{
              type: 'p',
              text: 'Our swimming pool is open daily from **' + RESORT_INFO.poolHours + '** for guests, with complimentary pool towels provided poolside.'
            }]
          };
        }
        if (hasPhrase(text, 'wifi') || hasPhrase(text, 'internet')) {
          return {
            blocks: [{
              type: 'p',
              text: 'Complimentary high-speed **Wi-Fi** is available throughout the resort; access credentials are provided at check-in.'
            }]
          };
        }
        if (hasPhrase(text, 'restaurant') || hasPhrase(text, 'food') || hasPhrase(text, 'dining') || hasPhrase(text, 'breakfast')) {
          return {
            blocks: [{
              type: 'p',
              text: 'Our on-site dining service offers local and international dishes, refreshments, and room service, with breakfast included in select packages.'
            }]
          };
        }
        if (hasPhrase(text, 'spa') || hasPhrase(text, 'massage')) {
          return {
            blocks: [{
              type: 'p',
              text: 'Our **Spa** provides massages, facials, and body therapies. Advance booking via **' + RESORT_INFO.phone + '** is recommended to secure your preferred time.'
            }]
          };
        }
        if (hasPhrase(text, 'parking')) {
          return {
            blocks: [{
              type: 'p',
              text: 'Complimentary **24/7 monitored, well-lit secure parking** is available on-site for all guests.'
            }]
          };
        }
        return {
          blocks: [
            { type: 'p', text: 'Dreamland offers a full range of guest amenities:' },
            {
              type: 'ul',
              items: [
                '**Swimming pool** (open ' + RESORT_INFO.poolHours + ', complimentary towels)',
                '**Cozy rooms, cottages, villas, and suites** with complimentary high-speed **Wi-Fi**',
                '**On-site dining & refreshments** plus room service',
                '**Spa treatments & fitness center** (advance spa booking recommended)',
                '**24/7 reception and free monitored parking** set within scenic gardens'
              ]
            }
          ],
          chips: [
            { label: 'Pool hours', message: 'What time does the pool open?' },
            { label: 'Room rates', message: 'What are your room rates?' }
          ]
        };
      }

      if (intent === 'payment_credit') {
        return {
          blocks: [
            { type: 'p', text: 'Dreamland bookings in **My Cart** are paid seamlessly using **My Credit**:' },
            {
              type: 'ul',
              items: [
                '**Supported top-up vouchers**: ' + RESORT_INFO.voucherProviders.join(', ') + '.',
                '**How to top up**: Open **My Credit** from your account menu, click **Top Up**, select your provider, and enter your voucher PIN.',
                '**Receipt & confirmation**: Paid bookings immediately generate a confirmed ticket in **My Bookings**, a confirmation email, and a record in **Transactions Summary**.'
              ]
            }
          ],
          chips: [
            { label: 'Check my balance', message: 'What is my credit balance?' },
            { label: 'Transaction history', message: 'Where do I see my transactions?' }
          ]
        };
      }

      if (intent === 'account_profile') {
        if (hasPhrase(text, 'password') || hasPhrase(text, 'forgot') || hasPhrase(text, 'reset')) {
          return {
            blocks: [{
              type: 'p',
              text: 'To reset your password, select **Forgot password?** on the sign-in form. A **5-character recovery code** will be sent to your registered email so you can set a new password securely.'
            }]
          };
        }
        if (hasPhrase(text, 'register') || hasPhrase(text, 'sign up')) {
          return {
            blocks: [{
              type: 'p',
              text: 'To create an account, open **Register** on the sign-in page, enter your full name, email, phone number, and password, and confirm with the **5-character verification code** sent to your email.'
            }]
          };
        }
        return {
          blocks: [{
            type: 'p',
            text: 'Through the **My Account** menu, you can review your profile details, manage **My Credit**, inspect **My Cart**, view or refund tickets in **My Bookings**, and audit **Transactions Summary**.'
          }]
        };
      }

      if (intent === 'transactions') {
        return {
          blocks: [{
            type: 'p',
            text: 'Open **Transactions Summary** from your account menu to view a complete timestamped ledger of your voucher top-ups, booking payments, and refunds, including reference numbers and amounts.'
          }]
        };
      }

      if (intent === 'location_directions') {
        return {
          blocks: [{
            type: 'p',
            text: 'Dreamland is located in **' + RESORT_INFO.location + '**. For arrival guidance or landmark directions, reach our 24/7 front desk at **' + RESORT_INFO.phone + '** or **' + RESORT_INFO.email + '**.'
          }]
        };
      }

      if (intent === 'contact_support') {
        return {
          blocks: [
            { type: 'p', text: 'Our Dreamland hospitality team is available **' + RESORT_INFO.hours + '**:' },
            {
              type: 'ul',
              items: [
                '**Phone / Front Desk**: **' + RESORT_INFO.phone + '**',
                '**Email**: **' + RESORT_INFO.email + '**',
                '**Location**: **' + RESORT_INFO.location + '**'
              ]
            }
          ]
        };
      }

      if (intent === 'policies_rules') {
        if (hasPhrase(text, 'pet') || hasPhrase(text, 'dog') || hasPhrase(text, 'cat') || hasPhrase(text, 'animal')) {
          return {
            blocks: [{
              type: 'p',
              text: 'Pets are not permitted in guest rooms to preserve comfort for all visitors. Certified **service animals** with documentation are welcome with advance notice to **' + RESORT_INFO.email + '**.'
            }]
          };
        }
        if (hasPhrase(text, 'smoke') || hasPhrase(text, 'smoking')) {
          return {
            blocks: [{
              type: 'p',
              text: 'All rooms and indoor spaces at Dreamland are **smoke-free**. Smoking is permitted strictly in designated outdoor areas.'
            }]
          };
        }
        return {
          blocks: [
            { type: 'p', text: 'Key Dreamland resort guidelines include:' },
            {
              type: 'ul',
              items: [
                '**Cancellation**: Free cancellation up to **48 hours** before check-in.',
                '**Quiet hours**: **' + RESORT_INFO.quietHours + '**.',
                '**Smoke-free indoors**: Designated outdoor smoking areas only.',
                '**Pets**: Not permitted in rooms (documented service animals welcome with advance notice).'
              ]
            }
          ]
        };
      }

      if (intent === 'special_requests') {
        return {
          blocks: [{
            type: 'p',
            text: 'We would be pleased to help plan birthdays, anniversaries, corporate gatherings, or private celebrations. You can include special requests directly in the booking form notes or call **' + RESORT_INFO.phone + '** (or email **' + RESORT_INFO.email + '**) in advance.'
          }]
        };
      }

      if (intent === 'transport') {
        return {
          blocks: [{
            type: 'p',
            text: 'Local transfers and travel coordination can be arranged upon request. Please share your arrival details with our team at **' + RESORT_INFO.email + '** or **' + RESORT_INFO.phone + '** ahead of your visit.'
          }]
        };
      }

      if (intent === 'nearby') {
        return {
          blocks: [{
            type: 'p',
            text: 'Located in **' + RESORT_INFO.location + '**, Dreamland offers convenient access to scenic natural landscapes, local markets, and outdoor excursions. Our 24/7 front desk can recommend activities tailored to your visit.'
          }]
        };
      }

      if (intent === 'admin_help') {
        return {
          blocks: [
            { type: 'p', text: 'Authorized administrators on the **Resort Management Console** can:' },
            {
              type: 'ul',
              items: [
                'Monitor live stats (total users, confirmed bookings, revenue, and pending tickets).',
                'Activate or disable accounts, update roles, and issue **My Credit** adjustments.',
                'Process booking refunds and update support ticket statuses.'
              ]
            }
          ]
        };
      }

      if (intent === 'gratitude') {
        return {
          blocks: [{
            type: 'p',
            text: 'You are most welcome. Please let me know if you need help estimating another stay, checking policies, or managing your bookings.'
          }]
        };
      }

      if (intent === 'farewell') {
        return {
          blocks: [{
            type: 'p',
            text: 'Thank you for choosing **Dreamland**. We look forward to welcoming you in Burgersfort and wish you a wonderful day.'
          }]
        };
      }

      return null;
    }

    function respond(rawMessage) {
      var text = normalizeText(rawMessage);
      if (!text) {
        return {
          text: 'How may I assist you with your Dreamland visit today?',
          blocks: [{ type: 'p', text: 'How may I assist you with your Dreamland visit today?' }],
          chips: [],
          intent: 'empty',
          meta: {}
        };
      }

      state.turnCount += 1;
      var entities = extractEntities(text);
      var scores = scoreIntents(text, entities, state);
      var ranked = rankIntents(scores);

      if (ranked.length === 0) {
        return {
          text: 'I can assist with room and package rates, personalized stay cost estimates, check-in policies, amenities, My Credit top-ups, and bookings. Which topic would you like to explore?',
          blocks: [{
            type: 'p',
            text: 'I can assist with **room and package rates**, **stay cost estimates** (for example, "Deluxe Room for 2 guests"), **check-in policies**, **amenities**, **My Credit top-ups**, and **My Bookings**. Which topic would you like to explore?'
          }],
          chips: [
            { label: 'Room & package rates', message: 'What are your room rates?' },
            { label: 'Estimate a stay', message: 'How much is a Deluxe Room for 2 guests?' },
            { label: 'Amenities', message: 'What amenities do you have?' },
            { label: 'Contact front desk', message: 'How do I contact support?' }
          ],
          intent: 'clarify',
          meta: { entities: entities }
        };
      }

      var primary = ranked[0];
      var chosenIntents = [primary.intent];

      // Support multi-intent queries cleanly (excluding greeting/gratitude chaining noise unless only pair)
      var suppressSecondary = { greeting: true, gratitude: true, farewell: true, identity: true };
      if (ranked.length > 1) {
        var secondary = ranked[1];
        if (
          secondary.score >= 5 &&
          secondary.score >= primary.score * 0.55 &&
          !suppressSecondary[secondary.intent] &&
          !(primary.intent === 'quote_calculate' && secondary.intent === 'pricing_rates') &&
          !(primary.intent === 'pricing_rates' && secondary.intent === 'booking_process') &&
          !(primary.intent === 'quote_calculate' && secondary.intent === 'booking_process')
        ) {
          chosenIntents.push(secondary.intent);
        }
      }

      var allBlocks = [];
      var chips = [];
      for (var i = 0; i < chosenIntents.length; i += 1) {
        var section = buildSingleIntentSection(chosenIntents[i], text, entities);
        if (section) {
          allBlocks = allBlocks.concat(section.blocks);
          if (i === 0 && section.chips) {
            chips = section.chips;
          }
        }
      }

      state.lastIntent = primary.intent;
      if (entities.categories.length > 0) {
        state.lastCategory = entities.categories[0];
      }

      return {
        text: renderBlocksToText(allBlocks),
        blocks: allBlocks,
        chips: chips,
        intent: primary.intent,
        intents: chosenIntents,
        meta: { entities: entities, scores: scores }
      };
    }

    return {
      respond: respond,
      setLiveContext: setLiveContext,
      getState: function () { return Object.assign({}, state); },
      getLiveContext: function () { return Object.assign({}, liveContext); },
      calculateOptionEstimate: calculateOptionEstimate
    };
  }

  // Safe DOM renderer for formatted text (**bold** only)
  function appendFormattedText(parent, text) {
    var parts = String(text || '').split(/(\*\*[^*]+\*\*)/g);
    for (var i = 0; i < parts.length; i += 1) {
      var part = parts[i];
      if (!part) continue;
      if (part.length > 4 && part.slice(0, 2) === '**' && part.slice(-2) === '**') {
        var strong = document.createElement('strong');
        strong.textContent = part.slice(2, -2);
        parent.appendChild(strong);
      } else {
        parent.appendChild(document.createTextNode(part));
      }
    }
  }

  function renderBlocksToDom(bubble, blocks) {
    for (var i = 0; i < blocks.length; i += 1) {
      var b = blocks[i];
      if (b.type === 'p') {
        var p = document.createElement('p');
        p.className = 'kyliee-p';
        appendFormattedText(p, b.text);
        bubble.appendChild(p);
      } else if (b.type === 'ul') {
        var ul = document.createElement('ul');
        ul.className = 'kyliee-list';
        for (var j = 0; j < b.items.length; j += 1) {
          var li = document.createElement('li');
          appendFormattedText(li, b.items[j]);
          ul.appendChild(li);
        }
        bubble.appendChild(ul);
      } else if (b.type === 'gallery') {
        var grid = document.createElement('div');
        grid.className = 'kyliee-gallery-grid';
        for (var g = 0; g < b.items.length; g += 1) {
          var item = b.items[g];
          var card = document.createElement('div');
          card.className = 'kyliee-gallery-card';
          var img = document.createElement('img');
          img.src = item.imageUrl;
          img.alt = item.title;
          img.loading = 'lazy';
          var cap = document.createElement('div');
          cap.className = 'kyliee-gallery-caption';
          var titleEl = document.createElement('strong');
          titleEl.textContent = item.title;
          var descEl = document.createElement('span');
          descEl.textContent = item.caption;
          cap.appendChild(titleEl);
          cap.appendChild(descEl);
          card.appendChild(img);
          card.appendChild(cap);
          grid.appendChild(card);
        }
        bubble.appendChild(grid);
        if (typeof document !== 'undefined' && document.getElementById('openGallery')) {
          var openGalleryBtn = document.createElement('button');
          openGalleryBtn.type = 'button';
          openGalleryBtn.className = 'kyliee-gallery-open-btn';
          openGalleryBtn.setAttribute('data-gallery-filter', b.filter || 'all');
          openGalleryBtn.textContent = 'Open Full Dreamland Gallery';
          bubble.appendChild(openGalleryBtn);
        }
      }
    }
  }

  function injectExtraStyles() {
    if (typeof document === 'undefined' || document.getElementById('kylieeEnhancedStyles')) return;
    var style = document.createElement('style');
    style.id = 'kylieeEnhancedStyles';
    style.textContent = [
      '.kyliee-message-bubble .kyliee-p { margin: 0 0 8px; }',
      '.kyliee-message-bubble .kyliee-p:last-child { margin-bottom: 0; }',
      '.kyliee-message-bubble .kyliee-list { margin: 4px 0 8px; padding-left: 18px; }',
      '.kyliee-message-bubble .kyliee-list:last-child { margin-bottom: 0; }',
      '.kyliee-message-bubble .kyliee-list li { margin-bottom: 4px; }',
      '.kyliee-message-bubble .kyliee-list li:last-child { margin-bottom: 0; }',
      '.kyliee-followups { display: flex; flex-wrap: wrap; gap: 6px; margin: 2px 0 12px; }',
      '.kyliee-gallery-grid { display: grid; gap: 8px; margin: 8px 0 6px; }',
      '.kyliee-gallery-card { border: 1px solid var(--line, #e2d9cd); border-radius: 10px; overflow: hidden; background: var(--cream, #fbf9f6); }',
      '.kyliee-gallery-card img { width: 100%; height: 112px; object-fit: cover; display: block; }',
      '.kyliee-gallery-caption { padding: 6px 8px; display: flex; flex-direction: column; gap: 2px; font-size: 0.78rem; }',
      '.kyliee-gallery-caption span { color: var(--muted, #5c6b70); font-size: 0.74rem; }',
      '.kyliee-gallery-open-btn { margin-top: 4px; padding: 6px 10px; border-radius: 999px; border: 1px solid rgba(47, 125, 122, 0.35); background: #edf5f4; color: var(--sea-dark, #1f5f5d); font-size: 0.78rem; font-weight: 600; cursor: pointer; }'
    ].join('\n');
    document.head.appendChild(style);
  }

  function initWidget() {
    if (typeof document === 'undefined') return null;

    var kylieeToggle = document.getElementById('kylieeToggle');
    var kylieeWindow = document.getElementById('kylieeWindow');
    var kylieeClose = document.getElementById('kylieeClose');
    var kylieeInput = document.getElementById('kylieeInput');
    var kylieeSend = document.getElementById('kylieeSend');
    var kylieeMessages = document.getElementById('kylieeMessages');
    var kylieeQuickReplies = document.getElementById('kylieeQuickReplies');

    if (!kylieeToggle || !kylieeWindow || !kylieeClose || !kylieeInput || !kylieeSend || !kylieeMessages) {
      return null;
    }

    injectExtraStyles();

    var page = 'user_menu';
    if (typeof window !== 'undefined' && window.location && window.location.pathname) {
      if (window.location.pathname.indexOf('admin') !== -1) page = 'admin';
      else if (window.location.pathname.indexOf('bookings') !== -1) page = 'bookings';
    }

    var engine = createEngine({ page: page });
    var liveLoaded = false;

    function fetchJsonQuiet(url) {
      if (typeof fetch !== 'function') return Promise.resolve(null);
      return fetch(url, { credentials: 'same-origin', cache: 'no-store' })
        .then(function (res) { return res.ok ? res.json() : null; })
        .catch(function () { return null; });
    }

    function refreshLiveContext(force) {
      if (liveLoaded && !force) return Promise.resolve();
      liveLoaded = true;
      return fetchJsonQuiet('/api/session').then(function (session) {
        if (!session) {
          engine.setLiveContext({ session: null, creditBalanceCents: null, cartItems: null, bookedTickets: null });
          return;
        }
        engine.setLiveContext({ session: session });
        return Promise.all([
          fetchJsonQuiet('/api/credit'),
          fetchJsonQuiet('/api/cart'),
          fetchJsonQuiet('/api/bookings')
        ]).then(function (results) {
          engine.setLiveContext({
            creditBalanceCents: results[0] && typeof results[0].creditBalanceCents === 'number' ? results[0].creditBalanceCents : null,
            cartItems: results[1] && Array.isArray(results[1].items) ? results[1].items : null,
            bookedTickets: results[2] && Array.isArray(results[2].tickets) ? results[2].tickets : null
          });
        });
      });
    }

    function openKyliee() {
      kylieeWindow.classList.add('open');
      kylieeToggle.classList.add('hidden');
      refreshLiveContext(true);
      setTimeout(function () { kylieeInput.focus(); }, 120);
    }

    function closeKyliee() {
      kylieeWindow.classList.remove('open');
      kylieeToggle.classList.remove('hidden');
    }

    function removeExistingFollowups() {
      var existing = kylieeMessages.querySelectorAll('.kyliee-followups');
      for (var i = 0; i < existing.length; i += 1) {
        existing[i].remove();
      }
    }

    function addMessage(content, isUser) {
      var messageDiv = document.createElement('div');
      messageDiv.className = 'kyliee-message ' + (isUser ? 'user' : 'bot');
      var bubble = document.createElement('div');
      bubble.className = 'kyliee-message-bubble';
      if (isUser || typeof content === 'string') {
        bubble.textContent = typeof content === 'string' ? content : content.text;
      } else if (content && Array.isArray(content.blocks)) {
        renderBlocksToDom(bubble, content.blocks);
      }
      messageDiv.appendChild(bubble);
      kylieeMessages.appendChild(messageDiv);

      if (!isUser && content && Array.isArray(content.chips) && content.chips.length > 0) {
        var chipRow = document.createElement('div');
        chipRow.className = 'kyliee-followups';
        for (var i = 0; i < content.chips.length; i += 1) {
          var chipBtn = document.createElement('button');
          chipBtn.type = 'button';
          chipBtn.className = 'kyliee-chip';
          chipBtn.setAttribute('data-message', content.chips[i].message);
          chipBtn.textContent = content.chips[i].label;
          chipRow.appendChild(chipBtn);
        }
        kylieeMessages.appendChild(chipRow);
      }

      kylieeMessages.scrollTop = kylieeMessages.scrollHeight;
    }

    function showTypingIndicator() {
      var typingDiv = document.createElement('div');
      typingDiv.className = 'kyliee-message bot';
      var bubble = document.createElement('div');
      bubble.className = 'kyliee-message-bubble kyliee-typing';
      bubble.setAttribute('aria-label', 'Kyliee is typing');
      bubble.innerHTML = '<span></span><span></span><span></span>';
      typingDiv.appendChild(bubble);
      kylieeMessages.appendChild(typingDiv);
      kylieeMessages.scrollTop = kylieeMessages.scrollHeight;
      return typingDiv;
    }

    function sendMessage(presetText) {
      var message = (typeof presetText === 'string' ? presetText : kylieeInput.value).trim();
      if (!message) return;

      if (kylieeQuickReplies && kylieeQuickReplies.parentNode) {
        kylieeQuickReplies.remove();
      }
      removeExistingFollowups();

      addMessage(message, true);
      if (typeof presetText !== 'string') {
        kylieeInput.value = '';
      }

      var typingIndicator = showTypingIndicator();
      var lower = message.toLowerCase();
      var needsFreshLive = lower.indexOf('my ') !== -1 || lower.indexOf('balance') !== -1 || lower.indexOf('cart') !== -1 || lower.indexOf('booking') !== -1;

      var ready = needsFreshLive ? refreshLiveContext(true) : Promise.resolve();
      ready.then(function () {
        setTimeout(function () {
          if (typingIndicator && typingIndicator.parentNode) {
            typingIndicator.remove();
          }
          var reply = engine.respond(message);
          addMessage(reply, false);
        }, 360);
      });
    }

    kylieeToggle.addEventListener('click', openKyliee);
    kylieeClose.addEventListener('click', closeKyliee);
    kylieeSend.addEventListener('click', function () { sendMessage(); });
    kylieeInput.addEventListener('keypress', function (event) {
      if (event.key === 'Enter') sendMessage();
    });

    kylieeMessages.addEventListener('click', function (event) {
      var galleryBtn = event.target.closest('.kyliee-gallery-open-btn');
      if (galleryBtn) {
        event.stopPropagation();
        var openBtn = document.getElementById('openGallery');
        var filterKey = galleryBtn.getAttribute('data-gallery-filter') || 'all';
        if (openBtn) {
          openBtn.click();
          var filterBtn = document.querySelector('#galleryFilters [data-gallery-filter="' + filterKey + '"]');
          if (filterBtn) filterBtn.click();
        }
        return;
      }
      var chip = event.target.closest('.kyliee-chip');
      if (!chip) return;
      event.stopPropagation();
      sendMessage(chip.getAttribute('data-message') || chip.textContent);
    });

    document.addEventListener('click', function (event) {
      if (!document.contains(event.target)) return;
      if (kylieeWindow.classList.contains('open') &&
          !kylieeWindow.contains(event.target) &&
          !kylieeToggle.contains(event.target)) {
        closeKyliee();
      }
    });

    document.addEventListener('keydown', function (event) {
      if (event.key === 'Escape' && kylieeWindow.classList.contains('open')) {
        closeKyliee();
      }
    });

    return engine;
  }

  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') {
      document.addEventListener('DOMContentLoaded', initWidget);
    } else {
      initWidget();
    }
  }

  return {
    createEngine: createEngine,
    calculateOptionEstimate: calculateOptionEstimate,
    CATALOG: CATALOG,
    RESORT_INFO: RESORT_INFO
  };
}));
