import { copyFileSync } from 'fs'
copyFileSync(new URL('../../wombshine_ops/public/frontend/index.html', import.meta.url),
             new URL('../../wombshine_ops/www/ops.html', import.meta.url))
console.log('copied index.html to wombshine_ops/www/ops.html')
