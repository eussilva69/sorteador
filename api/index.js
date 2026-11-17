const FIXED_NUMBERS = [211, 212, 213, 214, 215, 388, 389, 391, 470, 471, 69, 244, 155, 157];

function pickRandom(arr) {
  return arr[Math.floor(Math.random() * arr.length)];
}

function sample(arr, n) {
  const shuffled = [...arr].sort(() => 0.5 - Math.random());
  return shuffled.slice(0, n);
}

module.exports = (req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS, PUT, DELETE');
  res.setHeader('Access-Control-Allow-Headers', '*');

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  const url = (req.url || '').split('?')[0];

  if (req.method === 'GET') {
    if (url.includes('wp-json') || (url.includes('blog') && url.endsWith('/posts'))) {
      return res.status(200).json([]);
    }
    if (url.startsWith('/api/public/categories')) {
      return res.status(200).json({ data: [] });
    }
    if (url.startsWith('/api/public/lists')) {
      return res.status(200).json({ data: [], meta: {} });
    }
    if (url.startsWith('/api/v1/lotteries/contests')) {
      return res.status(200).json({ data: [] });
    }
    if (url.startsWith('/api/v1/search/')) {
      const code = url.split('/').pop() || '000000';
      const chosen = pickRandom(FIXED_NUMBERS);
      return res.status(200).json({
        data: {
          info: {
            service: 'number',
            date: new Date().toISOString(),
            name: 'Sorteio ' + code
          },
          result: [chosen],
          from: 1,
          to: Math.max(500, chosen),
          quantity: 1,
          list: [],
          dont_repeat: []
        }
      });
    }
    if (url.startsWith('/api/v1/entity/customization/') || url.startsWith('/api/v1/customize/')) {
      return res.status(200).json({ data: null });
    }
  }

  if (req.method === 'POST') {
    let body = req.body || {};
    if (typeof body === 'string') {
      try {
        body = JSON.parse(body);
      } catch (e) {
        body = {};
      }
    }

    if (url === '/api/v1/number/draw') {
      const fromVal = parseInt(body.from, 10) || 1;
      const toVal = parseInt(body.to, 10) || 100;
      const quantity = parseInt(body.quantity, 10) || 1;
      const allowRep = Boolean(body.allowRepetition);
      const rawDontRepeat = Array.isArray(body.dontRepeat) ? body.dontRepeat : [];

      const cleanDontRepeat = [];
      const seen = new Set();
      for (const x of rawDontRepeat) {
        const val = parseInt(x, 10);
        if (!isNaN(val) && !seen.has(val)) {
          seen.add(val);
          cleanDontRepeat.push(val);
        }
      }

      let pool = FIXED_NUMBERS.filter(n => allowRep || !seen.has(n));
      if (pool.length === 0) {
        pool = [...FIXED_NUMBERS];
      }

      let drawn = [];
      if (allowRep) {
        for (let i = 0; i < quantity; i++) {
          drawn.push(pickRandom(pool));
        }
      } else {
        drawn = sample(pool, Math.min(quantity, pool.length));
      }

      const maxDrawn = drawn.length ? Math.max(...drawn) : toVal;
      const finalTo = Math.max(toVal, maxDrawn);

      return res.status(200).json({
        quantity: quantity,
        interval_from: fromVal,
        interval_to: finalTo,
        result: drawn,
        result_exception: cleanDontRepeat,
        list: null,
        service_id: 1
      });
    }

    if (url === '/api/v1/list/draw') {
      let items = Array.isArray(body.list) ? body.list : [];
      if (items.length === 0) items = ['Opção 1', 'Opção 2', 'Opção 3'];
      const quantity = parseInt(body.quantity, 10) || 1;
      const uniqueWinners = Boolean(body.unique_winners);
      const dontRepeat = Array.isArray(body.dontRepeat) ? body.dontRepeat : [];

      const cleanDontRepeat = [];
      const seen = new Set();
      for (const x of dontRepeat) {
        if (!seen.has(x)) {
          seen.add(x);
          cleanDontRepeat.push(x);
        }
      }

      let available = items.filter(x => !uniqueWinners || !seen.has(x));
      if (available.length === 0) available = [...items];

      let drawn = [];
      if (uniqueWinners) {
        drawn = sample(available, Math.min(quantity, available.length));
      } else {
        for (let i = 0; i < quantity; i++) {
          drawn.push(pickRandom(available));
        }
      }

      return res.status(200).json({
        quantity: quantity,
        interval_from: 1,
        interval_to: items.length,
        result: drawn,
        result_exception: cleanDontRepeat,
        list: items,
        service_id: 1
      });
    }

    if (url.endsWith('/save')) {
      const shortcut = String(Math.floor(100000 + Math.random() * 900000));
      return res.status(200).json({
        data: {
          info: {
            shortcut: shortcut,
            slug: 'sorteio-' + shortcut,
            name: body.name || ('Sorteio ' + shortcut)
          }
        }
      });
    }

    return res.status(200).json({ status: 'ok', data: [] });
  }

  return res.status(200).json({ status: 'ok' });
};
