PATCH
Flatten the Sigma Fulcrum master (`docs/brand/marks/sigma/sigma-fulcrum.svg`) so its gear cutout uses solid disc-colored geometry instead of `<mask>` and `fill-rule="evenodd"`, and regenerate the derived Sigma SVGs and `docs/brand/tiles.json` so `sigma-app-element-blue.svg` and `sigma-app-element-white.svg` are accepted directly by Anax `anax_logo.py`.
Projects that use `sigma-app-element-{blue,white}.svg` should re-copy those tiles when syncing the kit; other projects do nothing.
