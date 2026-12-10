# Retro Bowl Card Maker

**https://retrobowlcardmaker.com**

Retro Bowl photos in. Commemorative cards out.

This is a fan project that turns photos of players from one long Retro Bowl save (Nintendo Switch) into two-sided, pixel-art player cards. The cards are collected in an album on the site, along with leaderboards, an All-Stars lineup and the save's team-by-team history.

## How a card is made

To make a card, I take two photos of the TV (the player's profile and his stats screen) and ask for the card. The card maker then:

- reads and cross-checks the stats from the photos
- rebuilds the player's face from the game's own pixels and dresses him in his team's colors
- renders the front and back of the card
- adds the card to this repo, which publishes it to the site

## What's here

- `index.html`: the home page: the albums, the latest cards and the update log
- `album/1/`: Album 1, The Open Road: the card binder, leaderboards, Card Types, All-Stars and the save (`rules/` holds its House Rules)
- `about/`: why the project exists, how a card is made, FAQ
- `js/binder.js`: the card binder and viewer, shared by every album page
- `data/albums.json`: the albums shown on the home page
- `data/manifest.json`: every card with its stats
- `data/img/`, `data/thumbs/`: the card images
- `tools/seo_build.py`: refreshes the sitemap, `llms.txt` and the site's search data after cards are added

Not affiliated with New Star Games, and nothing is for sale. Retro Bowl is theirs.
