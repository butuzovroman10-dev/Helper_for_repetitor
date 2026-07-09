const express = require('express');
const router = express.Router();

router.get('/', (req, res) => {
  const today = new Date();
  const dates = [];
  for (let i = -2; i <= 2; i++) {
    const d = new Date(today);
    d.setDate(d.getDate() + i);
    dates.push(d.toISOString().split('T')[0]);
  }
  res.render('dashboard', {
    title: 'Панель',
    dates,
    additionalStyles: '<link rel="stylesheet" href="/css/dashboard.css">',
    additionalScripts: '<script src="/js/api.js"></script><script src="/js/dashboard.js"></script><script src="/js/selection.js"></script>'
  });
});
module.exports = router;