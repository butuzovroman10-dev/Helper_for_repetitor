const express = require('express');
const router = express.Router();

router.get('/', (req, res) => res.render('students/list', { title: 'Ученики' }));
router.get('/new', (req, res) => res.render('students/form', { title: 'Новый ученик', student: null }));
router.get('/:id', (req, res) => res.render('students/card', { title: 'Карточка ученика', id: req.params.id }));
router.get('/:id/edit', (req, res) => res.render('students/form', { title: 'Редактировать', student: { id: req.params.id } }));
module.exports = router;