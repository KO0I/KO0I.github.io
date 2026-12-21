---
layout: page
marain_title: "laysoeter skatsa"
title: Game Tools
permalink: /tools/
image: '/images/surf.png'
---

<link rel="stylesheet" href="{{ '/assets/marain/css/marain.css' | relative_url }}">

<style>
.tool-symbol--color-wheel {
  display: inline-block;
  color: #00ffff;
  font-size: 1.9em;
  line-height: 0.8;
  vertical-align: -0.08em;
  font-family: 'Noto Sans Egyptian Hieroglyphs', 'Segoe UI Historic', sans-serif;
}
@supports ((background-clip: text) or (-webkit-background-clip: text)) {
  .tool-symbol--color-wheel {
    background-image: linear-gradient(90deg, #ff6b6b, #ffb347, #ffe66d, #66e58f, #00ffff, #8ca9ff, #e08bff);
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
    -webkit-text-fill-color: transparent;
  }
}
@font-face {
  font-family: 'Sand-Marain specimen';
  src: url("{{ '/assets/fonts/sand-marain/Sand-Marain-Regular.woff2' | relative_url }}?v=0.6") format('woff2');
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}
@font-face {
  font-family: 'Sand specimen labels';
  src: url("{{ '/assets/fonts/sand-marain/Sand-Regular.woff2' | relative_url }}") format('woff2');
  font-weight: 400;
  font-style: normal;
  font-display: swap;
}
.sand-marain-showcase {
  margin: 24px 0 32px;
  padding: clamp(12px, 3vw, 24px);
  border: 1px solid #393642;
  border-radius: 12px;
  background: #191822;
  scroll-margin-top: 24px;
}
.sand-marain-showcase h4 { margin: 0 0 8px; color: #eee; }
.sand-marain-showcase__sample,
.sand-marain-showcase__input,
.sand-marain-showcase__glyph {
  font-family: 'Sand-Marain specimen', monospace;
  font-weight: 400;
  color: #edf5f5;
}
.sand-marain-showcase__sample {
  font-size: clamp(1.5rem, 3.7vw, 2.2rem);
  line-height: 1.4;
  margin: 12px 0 20px;
}
.sand-marain-showcase__alphabet,
.sand-marain-showcase__numerals {
  display: grid;
  gap: 6px;
}
.sand-marain-showcase__alphabet { grid-template-columns: repeat(13, minmax(0, 1fr)); }
.sand-marain-showcase__numerals { grid-template-columns: repeat(9, minmax(0, 1fr)); }
.sand-marain-showcase__tallies { grid-template-columns: repeat(9, minmax(0, 1fr)); }
.sand-marain-showcase__pair,
.sand-marain-showcase__number {
  display: grid;
  justify-items: center;
  padding: 6px 0;
  background: #242330;
  border-radius: 5px;
  text-align: center;
}
.sand-marain-showcase__label {
  font-family: 'Sand specimen labels', monospace;
  font-size: 0.9rem;
  line-height: 1.3;
  color: #b5c5cb;
}
.sand-marain-showcase__glyph {
  font-size: 1.8rem;
  line-height: 1.25;
  margin-bottom: 4px;
}
.sand-marain-showcase__numerals-heading {
  margin: 18px 0 8px;
  color: #eee;
}
.sand-marain-showcase__number .sand-marain-showcase__glyph {
  font-size: clamp(2rem, 4.5vw, 2.6rem);
}
.sand-marain-showcase__grid-alternate .sand-marain-showcase__glyph {
  font-feature-settings: 'ss02' 1;
}
.sand-marain-showcase__input {
  display: block;
  box-sizing: border-box;
  width: 100%;
  margin-top: 10px;
  padding: 6px 10px;
  border: 1px solid #797789;
  border-radius: 5px;
  background: #111019;
  font-size: clamp(2rem, 5vw, 3rem);
  line-height: 1.3;
}
.sand-marain-showcase__input::placeholder {
  font: 1rem 'Sand specimen labels', monospace;
  color: #b5c5cb;
}
.sand-marain-showcase__links {
  display: flex;
  flex-wrap: wrap;
  gap: 6px 16px;
  margin: 18px 0 0;
  font-size: 0.9rem;
}
@media (max-width: 740px) {
  .sand-marain-showcase__alphabet { grid-template-columns: repeat(7, minmax(0, 1fr)); }
  .sand-marain-showcase__numerals { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  .sand-marain-showcase__tallies { grid-template-columns: repeat(3, minmax(0, 1fr)); }
}
@media (max-width: 440px) {
  .sand-marain-showcase__alphabet { grid-template-columns: repeat(6, minmax(0, 1fr)); }
}
</style>

# <span class="marain">lasoeter skatsa</span>
*Laysoeter,*   *v.* to play (as in a videogame)

*Skatsa,*   *n.* writing tool (from pen to IDE)

---

# <span style="color: #fff;">Space Exploration Game</span>

#### <span style="color: #a860ff; font-size: 1.9em; line-height: 0.8; vertical-align: -0.08em;" aria-hidden="true">ᑝ</span> [Game Roadmap](/roadmap/)

#### <span style="color: pink; font-size: 1.9em; line-height: 0.8; vertical-align: -0.08em;" aria-hidden="true">ᐉ</span> Play Rasd Fastwalker League [in your browser](https://chipchirp.digital/rfl)

*Special Thanks to [Loren Schmidt](https://lorenschmidt.itch.io/) for the amazing Comanche renderer approach with overhangs, and for so many ideas about procedural generation*

*Special thanks to [runevision](https://github.com/runevision) for [Dither3D](https://github.com/runevision/Dither3D) and its fractal dithering approach.*

# <span style="color: #fff;">Tooling</span>

#### <span style="color: lightblue; font-size: 1.9em; font-family: 'Noto Sans Egyptian Hieroglyphs', 'Segoe UI Historic', sans-serif;" aria-hidden="true">𓎱</span> [Liquid Glass Lab]({{ '/tools/liquid-glass/' | relative_url }})

*Drag a WebGPU lens over text and color, tune the glass, and export your settings.*

*Based on [arya3d's liquid-glass-webgpu](https://github.com/arya3d/liquid-glass-webgpu).*

#### <span class="tool-symbol--color-wheel" aria-hidden="true">𓇳</span> [Color Wheel]({{ '/tools/color-wheel/' | relative_url }})

*Explore color harmonies, drag the points, and copy your palette.*

#### <font color="red" size=14>𓆝</font> [X-PixMap WorkBench](/tools/serializable-pixel-art) 
*(Special thanks to [Tea Reggi](https://reggi.com) for making and sharing the original workbench)*

####  <font color="orange" size=14>𓐍</font> [Planetary Climate Workbench](/tools/rfl-climate-workbench/dist)

*(Uses ExoPlaSim for terrestrials and magIC for gas giants, though I may "fake
out" the gas giants in the end)*


#### <font color="magenta" size=14>𓏲</font> [Nebula Workbench](/tools/rfl-nebula-workbench/dist)

*(Based heavily on [Don Juan Javier's Nebula Gen](https://donjuanjavier.itch.io/nebula-gen))*

#### <span style="color: #29B6FF; font-size: 1.9em; line-height: 0.8; vertical-align: -0.08em;" aria-hidden="true">𓆏</span> [Interiors Workbench](/tools/rfl-interiors-workbench/dist/)

*Explore interior volumes, rooms, and spatial layouts in the browser.*

#### <span style="color: #9ACD32; font-size: 1.9em; line-height: 0.8; vertical-align: -0.08em; font-family: 'Noto Sans Egyptian Hieroglyphs', 'Segoe UI Historic', sans-serif;" aria-hidden="true">𓆸</span> [Plant Workbench]({{ '/tools/rfl-plant-workbench/dist/' | relative_url }})


#### <span style="color: #c889bc; font-size: 1.9em; line-height: 0.8; vertical-align: -0.08em; font-family: 'Noto Sans Egyptian Hieroglyphs', 'Segoe UI Historic', sans-serif;" aria-hidden="true">𓂀</span> [Glitch Art]({{ '/tools/png-glitch/' | relative_url }})

*Databend PNG scanlines or JPEG compressed data with glitch-canvas and p5.glitch. Browser-local, with safe and raw exports.*

# <span style="color: #fff;">Waves &amp; Vibes</span>

#### <span style="color: #00ffff; font-size: 1.9em;" aria-hidden="true">∿</span> [CircuitJS Simulator]({{ '/tools/circuitjs/' | relative_url }})

*Build circuits, explore signals, and watch voltage and current change in your browser.*

#### <span style="color: #ffe34d; font-size: 1.9em; line-height: 0.8; vertical-align: -0.08em;" aria-hidden="true">ϟ</span> [Ball Lightning & Electromagnetic Fields]({{ '/tools/ball-lightning/' | relative_url }})

*Explore interactive Hopfion and Chandrasekhar–Kendall magnetic field visualizations.*

#  <font color="lightblue">Lore</font>

#### <font color="teal" size=12>𓍰</font> [Marain Dictionary](/marain/)

*(Mirror and extension of [The original Marain dictionary](https://marain-tools.netlify.app/))*

<section id="sand-marain" class="sand-marain-showcase" aria-labelledby="sand-marain-heading">
  <h4 id="sand-marain-heading">Sand-Marain v0.6</h4>
  <p>Geometric Marain letterforms, heavier capitals and base-nine numerals.</p>
  <p class="sand-marain-showcase__sample">laysoeter skatsa</p>
  <div class="sand-marain-showcase__alphabet" role="group" aria-label="Sand-Marain lowercase and uppercase alphabet">
    {% assign sand_marain_letters = 'a,b,c,d,e,f,g,h,i,j,k,l,m,n,o,p,q,r,s,t,u,v,w,x,y,z' | split: ',' %}
    {% for letter in sand_marain_letters %}
      <div class="sand-marain-showcase__pair">
        <span class="sand-marain-showcase__label">{{ letter }}</span>
        <span class="sand-marain-showcase__glyph" aria-hidden="true">{{ letter }}</span>
        <span class="sand-marain-showcase__label">{{ letter | upcase }}</span>
        <span class="sand-marain-showcase__glyph" aria-hidden="true">{{ letter | upcase }}</span>
      </div>
    {% endfor %}
  </div>
  <h5 class="sand-marain-showcase__numerals-heading">Counting in base nine</h5>
  <p>Each ellipse counts three. Seven and eight add rings between two ellipses. After eight the units roll over to the large zero ring. Type <code>10</code> for nine. The <code>9</code> key also draws zero.</p>
  <div class="sand-marain-showcase__numerals" role="group" aria-label="Sand-Marain numerals one through eight and zero">
    {% assign sand_marain_digits = '1,2,3,4,5,6,7,8,0' | split: ',' %}
    {% for digit in sand_marain_digits %}
      <div class="sand-marain-showcase__number">
        <span class="sand-marain-showcase__label">{{ digit }}</span>
        <span class="sand-marain-showcase__glyph" aria-hidden="true">{{ digit }}</span>
      </div>
    {% endfor %}
  </div>
  <h5 class="sand-marain-showcase__numerals-heading">Circle grid</h5>
  <p>OpenType stylistic set 2 draws each unit as a separate small ring.</p>
  <div class="sand-marain-showcase__numerals sand-marain-showcase__grid-alternate" role="group" aria-label="Sand-Marain circle grid one through eight and zero">
    {% for digit in sand_marain_digits %}
      <div class="sand-marain-showcase__number">
        <span class="sand-marain-showcase__label">{{ digit }}</span>
        <span class="sand-marain-showcase__glyph" aria-hidden="true">{{ digit }}</span>
      </div>
    {% endfor %}
  </div>
  <h5 class="sand-marain-showcase__numerals-heading" id="marain-tallies">Continuous tallies</h5>
  <p id="marain-tally-keys">On a US keyboard, hold Shift and press 1 through 9. On other layouts, type or paste <code>!@#$%^&amp;*(</code>.</p>
  <div class="sand-marain-showcase__numerals sand-marain-showcase__tallies" role="group" aria-label="Continuous tallies on Shift plus 1 through 9">
    {% assign sand_marain_keys = '!,@,#,$,%,^,&,*,(' | split: ',' %}
    {% for key in sand_marain_keys %}
      <div class="sand-marain-showcase__number">
        <span class="sand-marain-showcase__label">{{ forloop.index }}</span>
        <span class="sand-marain-showcase__glyph" aria-hidden="true">{{ key | escape }}</span>
      </div>
    {% endfor %}
  </div>
  <input type="text" class="sand-marain-showcase__input" aria-label="Try Sand-Marain" aria-describedby="marain-tally-keys" placeholder="Try the keys here" autocomplete="off" autocapitalize="off" spellcheck="false">
  <p class="sand-marain-showcase__links">
    <a href="{{ '/assets/fonts/sand-marain/Sand-Marain-Regular.ttf' | relative_url }}?v=0.6" download>TTF</a>
    <a href="{{ '/assets/fonts/sand-marain/Sand-Marain-Regular.woff2' | relative_url }}?v=0.6" download>WOFF2</a>
    <a href="https://github.com/KO0I/sand-font/tree/abe86c87bf337286ffdf7ff7db85859294346fb7">Font source</a>
    <a href="{{ '/assets/fonts/sand-marain/LICENSE.txt' | relative_url }}">GPL-3.0 license</a>
    <a href="{{ '/assets/fonts/sand-marain/FONT-EXCEPTION.md' | relative_url }}">Font embedding permission</a>
  </p>
</section>

#### <font color="green" size=14>𓆱</font> [Culture Ulterior Timeline](/culture-history/)

*(References [Culture Fandom Wiki](https://theculture.fandom.com/wiki/Timeline) for the main canonical timeline)*


### <span class="marain">HYLIG GUHNAYMERE ANONG</span>

---

## Gamedev Progress

Notes and screenshots from the development of **Rasd Fastwalker League**. These posts are rendered at build time from the site's existing Bluesky archive—no live embeds or browser-side feed scripts.

<div class="feature-list feature-list--gamedev">
  {% assign progress_count = 0 %}
  {% for post in site.posts %}
    {% if post.bsky_uri and post.tags contains 'rasdFastwalkerLeague' %}
      {% assign bsky_post_id = post.bsky_uri | split: '/' | last %}
      {% assign progress_text = post.content | markdownify | strip_html | normalize_whitespace | replace: 'View on Bluesky', '' | strip %}
      <article class="feature-list__item">
        <a class="feature-list__image" href="{{ post.url | relative_url }}">
          {% if post.image %}
            <img src="{{ post.image | relative_url }}" width="400" height="260" alt="{{ post.title | strip_html | escape }}" loading="lazy" decoding="async">
          {% else %}
            <img src="{{ '/images/surf.png' | relative_url }}" width="400" height="260" alt="Rasd Fastwalker League development" loading="lazy" decoding="async">
          {% endif %}
        </a>
        <div class="feature-list__copy">
          <time datetime="{{ post.date | date_to_xmlschema }}">{{ post.date | date: '%b %-d, %Y' }}</time>
          <h3><a href="{{ post.url | relative_url }}">{{ post.title | strip_html | escape }}</a></h3>
          <p>{{ progress_text | truncate: 280 | escape }}</p>
          <div class="feature-list__links">
            <a href="{{ post.url | relative_url }}">Read on ChipChirp →</a>
            <a href="https://bsky.app/profile/sesheta.chipchirp.digital/post/{{ bsky_post_id | escape }}" rel="noopener noreferrer">View on Bluesky ↗</a>
          </div>
        </div>
      </article>
      {% assign progress_count = progress_count | plus: 1 %}
      {% if progress_count >= 16 %}{% break %}{% endif %}
    {% endif %}
  {% endfor %}
  {% if progress_count == 0 %}<p>No game progress entries have been published yet.</p>{% endif %}
</div>

[More development posts on Bluesky](https://bsky.app/profile/sesheta.chipchirp.digital)
