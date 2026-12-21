(function () {
  var myBookingsLink = document.getElementById('myBookingsLink');
  if (!myBookingsLink) return;

  var ROOM_NAMES = {
    standard: 'Standard',
    deluxe: 'Deluxe',
    family: 'Family',
    suite: 'Suite'
  };
  var PACKAGE_LABELS = {
    'day-tour': 'Day Tour',
    overnight: 'Overnight Stay',
    event: 'Event / Gathering',
    'day-pass': 'Day Pass',
    picnic: 'Picnic / Gathering',
    room: 'Room',
    cottage: 'Cottage',
    villa: 'Villa',
    other: 'Other'
  };
  var ACCOM_PERIOD_LABELS = {
    '1-day': '1 Day',
    weekend: '1 Weekend',
    weekdays: '1 Weekdays (Mon-Fri)',
    week: '1 Week',
    '2-weeks': '2 Weeks',
    '1-month': '1 Month',
    '3-month': '3 Months',
    '6-month': '6 Months',
    '1-year': '1 Year'
  };

  function injectStyles() {
    if (document.getElementById('bookingsDrawerStyles')) return;
    var style = document.createElement('style');
    style.id = 'bookingsDrawerStyles';
    style.textContent = [
      '.bookings-overlay {',
      '  position: fixed;',
      '  inset: 0;',
      '  z-index: 90;',
      '  display: flex;',
      '  justify-content: flex-end;',
      '  background: rgba(31, 42, 46, 0);',
      '  visibility: hidden;',
      '  transition: background 0.25s ease, visibility 0.25s ease;',
      '}',
      '.bookings-overlay.open {',
      '  background: rgba(31, 42, 46, 0.42);',
      '  visibility: visible;',
      '}',
      '.bookings-drawer {',
      '  width: min(460px, 94vw);',
      '  height: 100%;',
      '  overflow-y: auto;',
      '  padding: 28px;',
      '  background: var(--white);',
      '  box-shadow: -12px 0 36px rgba(31, 42, 46, 0.16);',
      '  transform: translateX(100%);',
      '  transition: transform 0.25s ease;',
      '}',
      '.bookings-overlay.open .bookings-drawer { transform: translateX(0); }',
      '.bookings-drawer-header {',
      '  display: flex;',
      '  align-items: center;',
      '  justify-content: space-between;',
      '  gap: 16px;',
      '  padding-bottom: 16px;',
      '  border-bottom: 1px solid var(--line);',
      '}',
      '.bookings-drawer-header h2 {',
      '  margin: 0;',
      '  font-family: "Playfair Display", Georgia, serif;',
      '  color: var(--ink);',
      '}',
      '.bookings-close {',
      '  width: 38px;',
      '  height: 38px;',
      '  border: 1px solid var(--line);',
      '  border-radius: 50%;',
      '  background: var(--white);',
      '  color: var(--ink);',
      '  cursor: pointer;',
      '  font-size: 1.25rem;',
      '}',
      '.bookings-subtitle {',
      '  margin: 14px 0 0;',
      '  color: var(--muted);',
      '  font-size: 0.9rem;',
      '}',
      '.bookings-status {',
      '  margin: 10px 0 0;',
      '  color: var(--muted);',
      '  font-size: 0.9rem;',
      '}',
      '.bookings-list {',
      '  display: grid;',
      '  gap: 14px;',
      '  padding-top: 16px;',
      '}',
      '.bookings-ticket {',
      '  padding: 16px;',
      '  border: 1px solid var(--line);',
      '  border-radius: var(--radius);',
      '  background: var(--cream);',
      '}',
      '.bookings-ticket-header {',
      '  display: flex;',
      '  align-items: center;',
      '  justify-content: space-between;',
      '  gap: 10px;',
      '  margin-bottom: 8px;',
      '}',
      '.bookings-ticket-title {',
      '  margin: 0;',
      '  font-size: 1rem;',
      '  color: var(--ink);',
      '}',
      '.bookings-ticket-badge {',
      '  display: inline-block;',
      '  padding: 2px 10px;',
      '  border-radius: 999px;',
      '  background: rgba(47, 125, 122, 0.14);',
      '  color: var(--sea-dark);',
      '  font-size: 0.76rem;',
      '  font-weight: 700;',
      '  letter-spacing: 0.4px;',
      '  text-transform: uppercase;',
      '}',
      '.bookings-ticket-ref {',
      '  margin: 0 0 10px;',
      '  padding: 6px 10px;',
      '  border-radius: 6px;',
      '  background: var(--sand);',
      '  color: var(--ink);',
      '  font-size: 0.86rem;',
      '  font-weight: 600;',
      '  letter-spacing: 0.4px;',
      '}',
      '.bookings-detail {',
      '  margin: 4px 0;',
      '  color: var(--muted);',
      '  font-size: 0.88rem;',
      '  overflow-wrap: anywhere;',
      '}',
      '.bookings-empty { color: var(--muted); margin: 8px 0 0; }',
      '.bookings-action-link { display: inline-block; margin-top: 14px; }',
      '.bookings-refund-button {',
      '  width: 100%;',
      '  margin-top: 12px;',
      '  padding: 10px 16px;',
      '  border: 1px solid #a33b37;',
      '  border-radius: 6px;',
      '  background: transparent;',
      '  color: #a33b37;',
      '  font: inherit;',
      '  font-size: 0.9rem;',
      '  font-weight: 600;',
      '  cursor: pointer;',
      '  transition: background 0.2s ease, color 0.2s ease;',
      '}',
      '.bookings-refund-button:hover:not(:disabled) {',
      '  background: #a33b37;',
      '  color: var(--white);',
      '}',
      '.bookings-refund-button:disabled {',
      '  opacity: 0.6;',
      '  cursor: not-allowed;',
      '}',
      '.bookings-refund-status {',
      '  margin: 8px 0 0;',
      '  color: #a33b37;',
      '  font-size: 0.84rem;',
      '}',
      '.loader {',
      '  position: relative;',
      '  width: 50px;',
      '  height: 50px;',
      '  margin: 20px auto;',
      '}',
      '.loader::before,',
      '.loader::after {',
      '  content: \'\';',
      '  position: absolute;',
      '  inset: 0;',
      '  border-radius: 50%;',
      '  border: 3px solid transparent;',
      '}',
      '.loader::before {',
      '  border-top-color: #ff0000;',
      '  border-right-color: #ffffff;',
      '  border-bottom-color: #1a1aff;',
      '  border-left-color: #ffff00;',
      '  animation: spin 1.2s cubic-bezier(0.5, 0, 0.5, 1) infinite;',
      '}',
      '.loader::after {',
      '  inset: 4px;',
      '  border-top-color: #ff0066;',
      '  border-right-color: #999966;',
      '  border-bottom-color: #66ffff;',
      '  border-left-color: #001a00;',
      '  animation: spin 1.2s cubic-bezier(0.5, 0, 0.5, 1) infinite reverse;',
      '}',
      '.loader-inner {',
      '  position: absolute;',
      '  inset: 9px;',
      '  border-radius: 50%;',
      '  background: #3aeb34;',
      '  animation: pulse 1.5s ease-in-out infinite;',
      '}',
      '@keyframes spin {',
      '  0% { transform: rotate(0deg); }',
      '  100% { transform: rotate(360deg); }',
      '}',
      '@keyframes pulse {',
      '  0%, 100% { opacity: 0.8; transform: scale(0.95); }',
      '  50% { opacity: 1; transform: scale(1); }',
      '}',
      '.bookings-ticket.loading {',
      '  position: relative;',
      '  pointer-events: none;',
      '}',
      '.bookings-ticket-loader {',
      '  position: absolute;',
      '  top: 50%;',
      '  left: 50%;',
      '  transform: translate(-50%, -50%);',
      '  z-index: 11;',
      '  display: none;',
      '}',
      '.bookings-ticket.loading .bookings-ticket-loader {',
      '  display: block;',
      '}'
    ].join('\n');
    document.head.appendChild(style);
  }

  function createDrawer() {
    var existing = document.getElementById('bookingsOverlay');
    if (existing) return existing;
    var overlay = document.createElement('div');
    overlay.className = 'bookings-overlay';
    overlay.id = 'bookingsOverlay';
    overlay.setAttribute('aria-hidden', 'true');

    var drawer = document.createElement('aside');
    drawer.className = 'bookings-drawer';
    drawer.setAttribute('role', 'dialog');
    drawer.setAttribute('aria-modal', 'true');
    drawer.setAttribute('aria-labelledby', 'bookingsDrawerTitle');

    var header = document.createElement('div');
    header.className = 'bookings-drawer-header';

    var title = document.createElement('h2');
    title.id = 'bookingsDrawerTitle';
    title.textContent = 'My Bookings';

    var closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'bookings-close';
    closeBtn.id = 'bookingsClose';
    closeBtn.setAttribute('aria-label', 'Close My Bookings');
    closeBtn.textContent = '\u00D7';

    header.appendChild(title);
    header.appendChild(closeBtn);

    var subtitle = document.createElement('p');
    subtitle.className = 'bookings-subtitle';
    subtitle.textContent = 'Recent tickets you booked and paid for.';

    var status = document.createElement('p');
    status.className = 'bookings-status';
    status.id = 'bookingsStatus';
    status.setAttribute('role', 'status');
    status.setAttribute('aria-live', 'polite');

    var list = document.createElement('div');
    list.className = 'bookings-list';
    list.id = 'bookingsList';

    drawer.appendChild(header);
    drawer.appendChild(subtitle);
    drawer.appendChild(status);
    drawer.appendChild(list);
    overlay.appendChild(drawer);
    document.body.appendChild(overlay);
    return overlay;
  }

  injectStyles();
  var overlay = createDrawer();
  var closeButton = document.getElementById('bookingsClose');
  var statusEl = document.getElementById('bookingsStatus');
  var listEl = document.getElementById('bookingsList');
  var accountMenu = document.getElementById('accountMenu');
  var accountToggle = document.getElementById('accountToggle');
  var navLinks = document.getElementById('navLinks');
  var menuToggle = document.getElementById('menuToggle');

  function formatZar(amountCents) {
    return 'ZAR ' + (amountCents / 100).toLocaleString('en-US', {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2
    });
  }

  function formatPeriod(period) {
    if (!period) return '';
    return period.replace(/-/g, ' ').replace(/\b\w/g, function (ch) {
      return ch.toUpperCase();
    });
  }

  function formatBookedTimestamp(createdAt) {
    if (!createdAt) return '';
    return createdAt + ' UTC';
  }

  function appendDetail(container, label, value) {
    if (!value) return;
    var row = document.createElement('p');
    row.className = 'bookings-detail';
    row.textContent = label + ': ' + value;
    container.appendChild(row);
  }

  function renderSignInPrompt() {
    listEl.textContent = '';
    statusEl.textContent = '';

    var message = document.createElement('p');
    message.className = 'bookings-empty';
    message.textContent = 'Please sign in to view your recent booked tickets.';
    listEl.appendChild(message);

    var signInLink = document.getElementById('signInLink');
    if (signInLink) {
      var button = document.createElement('button');
      button.type = 'button';
      button.className = 'btn btn-primary bookings-action-link';
      button.textContent = 'Sign in';
      button.addEventListener('click', function () {
        closeBookings();
        signInLink.click();
      });
      listEl.appendChild(button);
    } else {
      var link = document.createElement('a');
      link.className = 'btn btn-primary bookings-action-link';
      link.href = 'index.html?bookingsSignIn=1';
      link.textContent = 'Sign in to view your bookings';
      listEl.appendChild(link);
    }
  }

  function renderTickets(tickets) {
    listEl.textContent = '';
    if (!tickets.length) {
      var empty = document.createElement('p');
      empty.className = 'bookings-empty';
      empty.textContent = 'You have no booked tickets yet.';
      listEl.appendChild(empty);

      var action = document.createElement('a');
      action.className = 'btn btn-primary bookings-action-link';
      action.href = 'bookings.html';
      action.textContent = 'Book a stay';
      if (document.getElementById('bookingForm')) {
        action.addEventListener('click', function (event) {
          event.preventDefault();
          closeBookings();
        });
      }
      listEl.appendChild(action);
      return;
    }

    tickets.forEach(function (ticket) {
      var card = document.createElement('article');
      card.className = 'bookings-ticket';

      var header = document.createElement('div');
      header.className = 'bookings-ticket-header';

      var details = ticket.details || {};
      var typeName = ticket.bookingType
        ? ticket.bookingType.charAt(0).toUpperCase() + ticket.bookingType.slice(1)
        : 'Booking';
      var titleText = typeName;
      if (ticket.bookingType === 'hotel' && details.hotelRoom) {
        var roomLabel = ROOM_NAMES[details.hotelRoom] || details.hotelRoom;
        titleText = 'Hotel \u00B7 ' + roomLabel + ' Room';
      } else if (ticket.bookingType === 'resort' && details.resortPackage) {
        titleText = 'Resort \u00B7 ' + (PACKAGE_LABELS[details.resortPackage] || details.resortPackage);
      } else if (ticket.bookingType === 'park' && details.parkPackage) {
        titleText = 'Park \u00B7 ' + (PACKAGE_LABELS[details.parkPackage] || details.parkPackage);
      } else if (ticket.bookingType === 'accommodation' && details.accomType) {
        titleText = 'Accommodation \u00B7 ' + (PACKAGE_LABELS[details.accomType] || details.accomType);
      }

      var title = document.createElement('h3');
      title.className = 'bookings-ticket-title';
      title.textContent = titleText;

      var badge = document.createElement('span');
      badge.className = 'bookings-ticket-badge';
      badge.textContent = 'Confirmed';

      header.appendChild(title);
      header.appendChild(badge);
      card.appendChild(header);

      var refRow = document.createElement('p');
      refRow.className = 'bookings-ticket-ref';
      refRow.textContent = 'Ticket ID: ' + ticket.bookingReference;
      card.appendChild(refRow);

      if (ticket.bookingType === 'hotel') {
        var periodLabel = formatPeriod(details.hotelPeriod);
        var roomName = ROOM_NAMES[details.hotelRoom] || details.hotelRoom || '';
        appendDetail(card, 'Guest', details.hotelName);
        appendDetail(card, 'Room Type', roomName + (periodLabel ? ' [' + periodLabel + ']' : ''));
        appendDetail(card, 'Guests', details.hotelGuests);
        if (details.hotelDate) {
          appendDetail(card, 'Date', details.hotelDate);
        } else if (details.hotelCheckIn && details.hotelCheckOut) {
          appendDetail(card, 'Check-in \u2013 Check-out', details.hotelCheckIn + ' to ' + details.hotelCheckOut);
        }
      } else if (ticket.bookingType === 'resort') {
        appendDetail(card, 'Guest', details.resortName);
        appendDetail(card, 'Package', PACKAGE_LABELS[details.resortPackage] || details.resortPackage);
        appendDetail(card, 'Guests', details.resortGuests);
        if (details.resortCheckIn && details.resortCheckOut) {
          appendDetail(card, 'Check-in \u2013 Check-out', details.resortCheckIn + ' to ' + details.resortCheckOut);
        }
        appendDetail(card, 'Duration', details.resortPriceDuration);
      } else if (ticket.bookingType === 'park') {
        appendDetail(card, 'Guest', details.parkName);
        appendDetail(card, 'Visit Type', PACKAGE_LABELS[details.parkPackage] || details.parkPackage);
        appendDetail(card, 'Visitors', details.parkVisitors);
        appendDetail(card, 'Visit Date', details.parkVisitDate);
      } else if (ticket.bookingType === 'accommodation') {
        appendDetail(card, 'Guest', details.accomName);
        appendDetail(card, 'Accommodation', PACKAGE_LABELS[details.accomType] || details.accomType);
        appendDetail(card, 'Guests', details.accomGuests);
        if (details.accomPeriod) {
          appendDetail(card, 'Stay Period', ACCOM_PERIOD_LABELS[details.accomPeriod] || details.accomPeriod);
        } else if (details.accomCheckIn && details.accomCheckOut) {
          appendDetail(card, 'Check-in \u2013 Check-out', details.accomCheckIn + ' to ' + details.accomCheckOut);
          appendDetail(card, 'Duration', details.accomPriceDuration);
        } else {
          appendDetail(card, 'Duration', details.accomPriceDuration);
        }
      } else {
        Object.keys(details).forEach(function (key) {
          if (key === 'bookingReference') return;
          appendDetail(card, key, details[key]);
        });
      }

      if (typeof ticket.amountCents === 'number') {
        appendDetail(card, 'Total Paid', formatZar(ticket.amountCents));
      }
      appendDetail(card, 'Booked', formatBookedTimestamp(ticket.createdAt));

      var refundButton = document.createElement('button');
      refundButton.type = 'button';
      refundButton.className = 'bookings-refund-button';
      refundButton.textContent = 'Refund Ticket';
      refundButton.setAttribute('aria-label', 'Refund ticket ' + ticket.bookingReference);

      var refundStatus = document.createElement('p');
      refundStatus.className = 'bookings-refund-status';
      refundStatus.setAttribute('role', 'status');
      refundStatus.setAttribute('aria-live', 'polite');

      var ticketLoader = document.createElement('div');
      ticketLoader.className = 'bookings-ticket-loader';
      var spinner = document.createElement('div');
      spinner.className = 'loader';
      var spinnerInner = document.createElement('div');
      spinnerInner.className = 'loader-inner';
      spinner.appendChild(spinnerInner);
      ticketLoader.appendChild(spinner);
      card.appendChild(ticketLoader);

      refundButton.addEventListener('click', function () {
        refundButton.disabled = true;
        refundStatus.textContent = 'Processing refund...';
        card.classList.add('loading');
        fetch('/api/bookings/' + encodeURIComponent(ticket.id) + '/refund', {
          method: 'POST',
          credentials: 'same-origin'
        })
          .then(function (response) {
            return response.json().catch(function () { return {}; }).then(function (data) {
              if (!response.ok) {
                throw new Error(data.error || 'Could not process this refund.');
              }
              return data;
            });
          })
          .then(function (result) {
            card.classList.remove('loading');
            var creditBalance = document.getElementById('creditBalance');
            if (creditBalance && typeof result.creditBalanceCents === 'number') {
              creditBalance.textContent = formatZar(result.creditBalanceCents);
            }
            statusEl.textContent =
              'Refunded ' + result.bookingReference + ' (' + formatZar(result.refundedAmountCents) + ' returned to My Credit).';
            card.remove();
            if (!listEl.querySelector('.bookings-ticket')) {
              renderTickets([]);
            }
          })
          .catch(function (error) {
            card.classList.remove('loading');
            refundButton.disabled = false;
            refundStatus.textContent = error.message || 'Could not process this refund.';
          });
      });

      card.appendChild(refundButton);
      card.appendChild(refundStatus);
      listEl.appendChild(card);
    });
  }

  function loadBookings() {
    statusEl.textContent = 'Loading your recent tickets...';
    return fetch('/api/bookings', { credentials: 'same-origin', cache: 'no-store' })
      .then(function (response) {
        return response.json().catch(function () { return {}; }).then(function (data) {
          if (response.status === 401) {
            renderSignInPrompt();
            return;
          }
          if (!response.ok) {
            throw new Error(data.error || 'Could not load your bookings.');
          }
          statusEl.textContent = '';
          renderTickets(data.tickets || []);
        });
      })
      .catch(function (error) {
        listEl.textContent = '';
        statusEl.textContent = error.message || 'Could not load your bookings.';
      });
  }

  function openBookings() {
    overlay.classList.add('open');
    overlay.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';
    if (accountMenu) accountMenu.classList.remove('open');
    if (accountToggle) accountToggle.setAttribute('aria-expanded', 'false');
    if (navLinks) navLinks.classList.remove('open');
    if (menuToggle) menuToggle.setAttribute('aria-expanded', 'false');
    loadBookings();
    window.setTimeout(function () {
      if (closeButton) closeButton.focus();
    }, 80);
  }

  function closeBookings() {
    overlay.classList.remove('open');
    overlay.setAttribute('aria-hidden', 'true');
    if (!document.querySelector('.modal-overlay.open, .credit-overlay.open, .cart-overlay.open')) {
      document.body.style.overflow = '';
    }
    if (accountToggle) accountToggle.focus();
    else myBookingsLink.focus();
  }

  myBookingsLink.addEventListener('click', function (event) {
    event.preventDefault();
    openBookings();
  });

  if (closeButton) closeButton.addEventListener('click', closeBookings);
  overlay.addEventListener('click', function (event) {
    if (event.target === overlay) closeBookings();
  });

  document.addEventListener('keydown', function (event) {
    if (event.key === 'Escape' && overlay.classList.contains('open')) {
      closeBookings();
    }
  });

  document.addEventListener('dreamland-bookings-updated', function () {
    if (overlay.classList.contains('open')) loadBookings();
  });

  if (new URLSearchParams(window.location.search).get('bookings') === '1') {
    openBookings();
  }
})();
