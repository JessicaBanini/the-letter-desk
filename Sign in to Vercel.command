#!/bin/zsh
# One-time sign-in so the writing desk can put letters online.
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
cd "$(dirname "$0")"
echo "A Vercel page will open. Sign in (or make a free account), then approve."
npx -y vercel@latest login && echo "\nSigned in. You can close this window and tell Claude it's done."
