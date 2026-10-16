<p align="center">
  <img src="docs/logo.svg" alt="" width="128" />
</p>
<h1 align="center">sketchif</h1>
<p align="center">
  <strong>A drawing that you can run.</strong><br />
  Press a part for its facts, follow what the system does, and switch a part off to see what still works.
</p>

<p align="center">
  <img src="docs/diagrams/shop.svg" alt="An online shop: the customer app and the support site talk to the shop API, which saves orders, asks the card company, and leaves emails in a queue." width="820" />
</p>

sketchif is a skill for your AI agent. You ask in your own words, and you get one HTML page that works
offline. Where nobody knows an answer, the page says "not known". It never guesses.

## Install

```sh
# macOS and Linux
curl -fsSL https://raw.githubusercontent.com/jonaskahn/sketchif/main/install.sh | sh
```

```powershell
# Windows (PowerShell)
irm https://raw.githubusercontent.com/jonaskahn/sketchif/main/install.ps1 | iex
```

It needs Python 3.10 or newer, and no packages. There are [more ways to install it](docs/install.md).

## Ask

| Say | Get |
| --- | --- |
| "draw what docker-compose.yml describes" | A map, with the source of every fact |
| "what if the card company is down?" | What still works, what stops, and where |
| "show what happens when a customer orders" | The run, step by step, with real times |
| "is this drawing still right?" | Every fact, looked up in its source |
| "what is different from last month?" | Both versions on one picture |
| "make a theme for a flower market" | Colours and fonts from that business |
| "give me this for draw.io" | SVG, PNG, video, draw.io, Mermaid or JSON |

[The guide](docs/guide.md) shows each one. To try it without an agent, save
[examples/shop.html](examples/shop.html) and open it in a browser.

## More

[The idea](docs/idea.md) · [Milestones](docs/milestones.md) · [Develop](docs/develop.md) ·
[Changelog](CHANGELOG.md)

## Licence

[GPL-3.0-only](LICENSE), also for the viewer inside each page. Your own data and words stay yours.
