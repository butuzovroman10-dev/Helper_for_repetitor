const express = require('express');
const router = express.Router();

router.get('/', (req, res) => res.render('lessons/calendar', { title: 'Календарь' }));
router.get('/list', (req, res) => res.render('lessons/list', { title: 'Список занятий' }));
module.exports = router;