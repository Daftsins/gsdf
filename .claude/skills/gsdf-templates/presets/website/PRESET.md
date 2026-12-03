# web preset (websites, web apps, WordPress/WooCommerce)
new-project finds the stack (package.json scripts, WordPress theme/plugin, static site) and writes
`verify.build`, `verify.test` and a `rebuild` that builds and serves/deploys locally. Visual checks are
agent steps (`{"agent": "open <url> at desktop and mobile width, compare with the mockup"}`).
