import {build} from 'esbuild';
await build({entryPoints:['react/main.jsx'], bundle:true, minify:true, outfile:'public/assets/booking-react.js',
  define:{'process.env.NODE_ENV':'"production"'}, target:['es2022'], legalComments:'eof'});
