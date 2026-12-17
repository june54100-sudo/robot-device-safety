const os = require('os');
const orig = os.hostname;
os.hostname = () => { const h = orig(); return /^[\x00-\x7f]*$/.test(h) ? h : 'devpc'; };
