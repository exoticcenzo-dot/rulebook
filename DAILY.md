# Daily episode routine

> **Updated 2026-11-16 by Vincenzo's request:** the Future song credit card was removed on purpose (videos now loop back to the opening shot), lessons are life rules from Episode 16, and the whole video is 20-25 seconds. If a run's instructions mention 10:00/18:00 slots, `credit_song`, a credit card check, 8-10 lines or ~35 seconds, those are out of date: follow this file and `series.json`.

One new episode a day, published at 20:00 Africa/Harare (13:00 US Eastern) on TikTok through vidIQ (since 2026-11-19; Metricool is no longer used). Episodes up to 24 went out twice a day; from Episode 25 (22 Nov) it is one a day at 20:00 only. Story and content rules live in `rules_for_daily_scripts` and `masterplan` in `series.json`.

## Length check (2026-11-30)
Scripts are 6-7 lines, one fewer than before: 8-line episodes ran 25.6-29.6 s against the 20-25 s limit. Before committing a script, run `python3 show.py duration N`. If it prints more than 25.0, cut or shorten a line and run it again.

## Script format
Copy `scripts/ep005.json`. Fields: ep, chapter, title, lesson, hook, caption, optional next, and shots[]. Each shot has set, cast (who, x, pose, face, mood), lines ([who, text, optional {mood, pose}]), and optional card, end, outro.
- who: cenzo, clyde, nia (displays MTORIRO), zeke (displays SOLO), maya (displays JAMAL). New characters go in `series.json` and `voices.py`.
- sets: harare, bulawayo, home, alley, villa, mansion, hotel, gameroom, gym, desk, plane, train, ship, tokyo, paris, dubai. Build every new country before using it, with its landmarks, shops and street life. Add new ones in `show.py` BUILDERS.
- Sets include `station` (Harare station) and `bulawayo_station` (same concourse, signed Bulawayo). Silent action lines use {"beat": seconds}; write them in brackets in the script, the brackets are not shown on screen.
- poses: stand, walk, sit, seat, seat2, eat, game, lift, curl (gym: lift or curl; desk: seat). Moods: neutral, happy, smug, shock, angry, focus.
- x between 200 and 850.
- Background people appear automatically and differ each episode. For a bigger crowd set `crowd` on a shot, for example 40; Episode 100 uses 120 or more on outdoor sets.
- hook: 2 lines at most, under 14 characters per line.
- card: the rule, spoken by EXOTICCENZO.
- Abroad: add `{"tr": "translated line"}` as each line's options, including the outro. No speech bubbles: abroad uses the same close-ups and English word captions, and the translation shows as a small subtitle above the speaker's head. tokyo=Japanese, paris=French, dubai=Arabic; on new countries set `lang` on the shot (ISO code) and add its font to LANG_FONT in show.py if not Latin, Cyrillic, Greek, Arabic or CJK. If no font exists, leave English and say so in the summary. Bubble colours change automatically.
- `vote`: list of the caption's 2 or 3 answer options (short, e.g. ["To say sorry", "The pages", "To join us"]). The end card shows them as A) B) C) with COMMENT A OR B, because TikTok comment polls cannot be created through any API. Set it on every episode. Next episode, count comments that are just a letter (or name an option) and follow the most-voted/most-liked.
- The story shot before the outro needs `end`: the cliffhanger question, 4 words or fewer. Pick the cliffhanger type from `cliffhanger_plan` in series.json and follow the CLIFFHANGERS rule: cut on the question not the answer, rotate the type, one open question, open the next episode on new tension (no recap), always pay it off. Log it as `cliffhanger_type`.
- Last shot has `"outro": true`: EXOTICCENZO alone, happy, same set, 1 short line.

## End of video
- next: leave unset; the end card says NEXT EPISODE TOMORROW (one episode a day). Never use NEXT EPISODE TONIGHT.
- End: no credits. The video loops: after the end card it cuts back for 0.9s to the opening shot with the hook on screen, so the replay feels seamless. Make the hook and the last line connect (the last line can lead straight into the hook). credit_song is no longer used.
- promo: leave unset. Paid adverts are off.

## 80-day countdown (from Episode 21)
Episode N is story DAY N-20 of 80 (Ep 100 = DAY 80/80, the final piece). The countdown shows in the status bar (e.g. '66 DAYS LEFT'); the renderer no longer draws a DAY badge. Caption: 'THE RULE BOOK Ep N (Day N-20/80)'. See the 80-DAY COUNTDOWN rule and plot_threads the_deadline (THE COLLECTOR) in series.json.

## Other files
- `fans.json`: comments read, fan cast, ideas, removal requests. Fan characters go in `series.json` with their TikTok username as the name.
- `trends.json`: current trends mapped to the story.
- `slang.json`: current American Gen Z slang and vetted Zimbabwean words, plus an avoid list. See the LANGUAGE AND RELATABILITY rule. Use one when it fits. Never add copyrighted songs.

## Look from Episode 15
From Episode 15 the renderer switches to the illustrated cartoon style on its own (`illus_from: 15` in series.json): big-head stickmen in real clothes, close-ups on whoever is talking, 2-3 word caption chunks at the bottom with the spoken word highlighted. Scripts don't need a `style` field. Keep lines short and punchy so the captions read well.

## Automatic polish (renderer, from 2026-11-16)
Punch-in zoom (~14%) and a short shake on shock/angry/happy lines, springy squash-and-stretch, idle blinks, caption colour per speaker (their accent), music ducked under dialogue, audio normalised to -14 LUFS. Use moods deliberately: shock/angry/happy lines get the punch-in, so save them for the 2-4 real punchlines and reactions per episode.
Crowds: outdoor extras freeze, turn toward the speaker and a few film on phones during shock/angry lines; Bucket Hat Guy (running gag) is hidden in every outdoor crowd. See the BACKGROUND rule.
Pun sign: one joke per episode from signs.json (shop board outdoors, poster indoors). Regulars: tout, aunty, fruit vendor, baguette man always in their spots (REGULARS in show.py).
Rewatch layer (automatic): 2-frame ghost flashes of the cliffhanger card at 3.2 s and 10.4 s; one secret frame at 5.0 s using the optional script field "secret". See the LOOPS AND REWATCH rule.

## Summary extras (from 2026-11-17 research)
- POLL TO PIN: TikTok creator comment polls take up to 5 options and a time limit; give the caption's options (2, or 3 on viewer-vote episodes) and suggest 24 hours.
- PLAYLIST: tell Vincenzo which TikTok playlist to add the episode to, one per chapter, named 'THE RULE BOOK Ch N: <chapter title>' (e.g. 'THE RULE BOOK Ch 2: THE SIGNATURE'), so new viewers can binge in order.
- Follow the CREATOR PLAYBOOK rule in series.json (save/share bait, viewer vote episodes, silent episode, Sunday CLYDE'S PLAN segment, Solo rivalry score, fans on background signs).

## Free edit layer (fx.py, from Episode 22; `fx_from` in series.json)
Replaces CapCut/Canva/Picsart-style polish with code, no credits: warm colour grade, soft bloom, vignette and light film grain; shot transitions rotating whip-pan, zoom-blur and glitch; captions that bounce in, with keywords/numbers bigger and flashing yellow; extra synthesized SFX (record scratch on every 2nd shock line, bass boom on the rule card and happy punchlines, riser into the end card, typewriter clicks on the question, phone blip on phone-prop shots, digital zap on glitch cuts). All automatic; scripts need nothing new. The cut into the final loop shot stays hard so the loop is seamless.

## Added 2026-11-18 (similar-content research)
- `open_loops` in series.json is the continuity ledger: cliffhangers come from it; close loops when paid off (CONTINUITY LEDGER rule). Callback to an earlier episode about every 3rd ep.
- Optional script field `shoutout`: {"user": "...", "text": "..."} shows COMMENT OF THE DAY on the outro (COMMENT OF THE DAY rule).
- Holiday specials (US Thanksgiving 26 Nov, Black Friday 27 Nov, Christmas, New Year) and a CLYDE TAKEOVER caption once a chapter (SPECIALS AND TAKEOVERS rule).

## Silent beats (from Episode 28)
For the chapter's silent episode, a line can take `{"beat": seconds}` (e.g. `["zeke", "(HOLDS OUT HIS HAND)", {"beat": 1.4, "mood": "neutral"}]`): no voice, the text shows as an on-screen action caption in the speaker's colour, and the mood still drives faces, punch-ins and SFX. A shot may have `"lines": []` when it only carries the rule `card`.

## Look update (2026-11-30, from vidIQ outlier research)
- Brighter, more saturated grade with a light vignette and less grain; transitions are short (about 2-3 frames) and no longer stack echo copies of captions.
- Hook frame shows only the hook: the red DAY N/80 badge moved to the end card, above the cliffhanger question.
- End card: darker backdrop, the cliffhanger question and the vote options big on a solid panel with COMMENT A OR B. No handle, no DAY badge. NEXT EPISODE TOMORROW is still spoken but no longer printed.
- Optional cast field `label` (12 characters max): a red name tag above the character's head while they speak, for the episode's concept (GREED, EGO, PRIDE). Can be set per line via the line options.
- Every 4th line of the episode (not a shock/angry/happy reaction) is framed as a wide two-shot.
- Rewatch ghost flashes are removed (they looked like a second video playing on top); the secret frame at 5.0 s stays.
- Optional script field `voted` (24 characters max): the vote result as a yellow badge above the hook on frame one, e.g. "87% OF YOU SAID LIE". Never invent a percentage; with 0-2 votes write "YOU CHOSE: LIE".
- Optional script field `status`: up to 2 chips (14 characters max each) near the top after the hook, e.g. ["68 DAYS LEFT", "PAGES 3/100", "SOLO 2-1 CLYDE"]. Hidden on the hook frame, rule card and end card.
- Optional shot field `split`: ["LEFT LABEL", "RIGHT LABEL"] (12 characters max each) with 2+ cast: a split screen with the first cast member on the left (red label) and the second on the right (green label), captions across the bottom. Not on the hook shot, the end shot or the outro.

## Cinematic layer and edit tools (2026-11-30, from Ep 35: `cine_from` in series.json)
Automatic (cine.py): background and characters are separate layers, so the camera does parallax (background moves ~55% as much), the background softens in close-ups (depth of field), the leads get a warm rim light and soft ground shadows, shock/angry lines get a 2.5-degree dutch tilt, and each set gets atmosphere (mist at falls/vicfalls, dust in streets and markets, light shafts indoors). The music cuts and a deep BRAAM hits on the end card.
Script options:
- Line option `status`: replaces the status chips from that line on; changed chips pop with a tick. A chip starting with "!" is red.
- Line option `callout` (14 characters max) with optional `good: true`: a red (buzz) or green (chime) pop-up above the speaker.
- Line option `drop: true`: cuts the music for the rest of that shot (max 3 s) with a BRAAM.
- Shot option `mystery: true`: purple light, glitch flicker, status numbers flicker to ?, BRAAM. Pair with a cast `label` of "???".
- Shot option `rewind: true`: a 0.7 s VHS rewind of the previous shot plays first (adds 0.7 s).
Render time is about 5 minutes per episode with the cinematic layer.

## Less text on screen (2026-11-30)
The watermark tag "THE RULE BOOK · EP N · @EXOTICCENZO" shows on every frame (restored 2026-12-01). No DAY badge anywhere; no handle on the end card; no fake Follow button. Status bar: 2 chips at most. Keep it that way: every extra line of text competes with the captions.

## Chapter blueprint (2026-11-30)
Before scripting the first episode of a chapter, write series.json `chapter_plans` for it (goal, pressure, the 10 endings first, 3 hints, turn, setback, vote, twist, next hook) and follow the 10 slots in the CHAPTER BLUEPRINT rule: opener, escalate, small win, but wait, mid-chapter turn, fallout, the stranger, setback, vote, finale.

## Character animation (2026-11-30, from a frame-by-frame critique of Ep 33 and a 2.3M-view stickman cartoon)
All automatic, nothing to set in scripts:
- Lip-sync: the mouth opens small/wide with the voice; the face keeps the line's mood (talking no longer switches to the shocked face).
- Eye-lines: pupils look at whoever is speaking (down/up when one is seated), with a quick glance away now and then.
- Gestures: each line picks one of 6 talking gestures (point, open palms, hand on chest, hand raised, counting, explaining) with a small wind-up, and the hand bounces with the voice. Clyde keeps still in phone/book prop shots so the prop stays in his hand.
- Idle sway on everyone, listeners nod, walking characters bob, shock lines shiver.
- Standing background extras sway and gesture.
- Cuts: mostly clean hard cuts and zooms, some whips; the glitch transition is only used into "mystery" shots.
- The cinematic layer tints the leads 18% toward the set's light.
So use moods deliberately: "shock", "angry", "happy" and "smug" show on the face for the whole line now.
- 3D look (cine layer): soft core shadow on the side away from the light plus the warm rim light, ambient occlusion at the feet, and a 3D extruded hook headline.
- Hair, buns, twists and beanie pom-poms trail the head's motion (follow-through).
- Walking: slower stride with a step bob; when everyone in a shot walks, the background travels under them so nobody skates on the spot.
- End card: lighter dim, and the vote panel slides up with a bounce.
- Backgrounds (2026-11-30): spray/clouds are soft and blurred (no jagged ink-outlined bubbles); roads have depth (lane dashes grow toward the viewer, tarmac lightens); pun signs and indoor signs use bigger text; background people vary (afros, buns, short hair, bags); the waterfall at "falls" animates; the loop back to the opening frame uses a zoom.

## Style bible tools (2026-12-01)
- Speaker "vo": EXOTICCENZO narrating (voice-over, deadpan). Shown as a wide shot with captions; add {"on": "<who>", "mood"/"act"/"react": ...} to steer someone on screen.
- Moods: neutral, happy, smug, smirk, sideeye, determined, relief, sad, shock, angry, focus, cry.
- Line option "act" (held): hips, cross, flex, facepalm, clap, shrug, point.
- Line option "react" (about 1.4 s from the line's start; "react_at" shifts it): take, jawdrop, laugh, freeze, cry.
- Shot field "whatif": true: the losing vote option, framed like a phone screen with a WHAT IF... banner.
- Shot field "night": true: cold dark set with a warm light pool on the cast.
- A status chip with a % (e.g. "TRUST 40%") gets a progress bar.
- Length is unchanged: 25.0 s or less, 6-7 lines in total; vo narration lines count toward them (see PACING).

## Crisp flat look (2026-12-01, series.json "look": "flat")
Backgrounds use the builders' own flat shapes with thin clean ink edges (no painterly filter); no grain, no bloom, no vignette, only a whisper of depth blur in close-ups; parallax camera, ground shadows and the tilt stay. Group shots frame the cast to fill the screen. Voices are no longer pitch-shifted. Shot field "props": [{"kind": sign|car|cake|money|box|bag|trophy|balloon, "x": 540, "text": "NOT TO:\nREUNION", "col": [B,G,R]}]: use a sign for literal sign gags, money for money jokes (it rains), etc. Set "look": "painted" to go back.

## Painted backgrounds (2026-12-01)
A location with an image at assets/bg/<set>.jpg (9:16, ground line at about 70% height, no people) uses that painted semi-realistic background instead of the code-drawn set, with real lens blur in close-ups. Painted so far: vicfalls, falls, bulawayo, harare, home, train, trainnight, plane, pariscafe, auction, ship, newyork. Other sets still use the code-drawn version until a painting is added. The renderer keeps the camera inside the picture.
- On painted locations the cast is relit from the painting (2026-12-01): key-light side and colour read from the painting, per-shape toon shadows on the far side of every inked shape, lit edges in the key colour, ambient colour and exposure matched, a soft light wrap, the painting's softness, and one shared film grain. Background people and pun signs are drawn inside the painting (smaller, softened, coloured by its light); indoor painted sets have no code-drawn crowd. Rendering takes about 1 s per frame (about 13 minutes per episode).

## Format toolkit (2026-12-02, from vidIQ outlier research; see the FORMAT TOOLKIT rule)
- Line option `gloss` (24 chars): a word explained in a cream pill under the status bar, e.g. "IWE = HEY YOU". Not on the first line.
- Line option `fact`: a green REAL: pill, e.g. "REAL: THE FALLS ARE 108 M TALL" (true facts only).
- Line option `notif`: {"from": "THE PROF", "text": "I'M ALREADY HERE"}: a phone notification drops in for the line (with a blip).
- Line option `blackout`: true or seconds into the line: 0.45 s black frame with a slam, music cut. The hit happens off screen.
- Line option `credit`: {"user": "handle", "what": "IDEA"} (or just the handle): "IDEA BY @HANDLE" pill under the captions with a chime. Real commenters only.
- Shot field `timecard`: "3 HOURS LATER..." full-screen purple sunburst card before the shot (adds 1.0 s; counts toward 25 s).
- Cast field `intro` (40 chars, lower case): NEW CHARACTER banner + name tag on that character's first line of the episode.
- Top-level `blank` (26 chars): fill-in-the-blank comment bar under the vote, e.g. "CLYDE SHOULD ___".
- End card now says TOP COMMENT PICKS: A OR B. Status chips with numbers count up/down when they change.

## Faces and framing (2026-12-02, from a 5.9M-view 2D skit breakdown and a frame critique of Ep 35)
All automatic:
- Close-ups put the face above the caption band (captions moved down to y 1300), so the mouth and lip-sync are never covered.
- Bigger eyes; "shock" eyes grow about 1.45x with pinprick pupils and lifted brows, and pop open even on sleepy/red-eyed characters (Clyde).
- Thicker brows that read at phone size; "angry" gets steep brows and lids that slant toward the nose.
- Eyelids stay inside the eye shape (no skin-coloured box over hair or hats).
- Mouth library while talking: small O on quiet syllables, open mouth with a top-teeth bar, wide open with tongue on loud ones; "angry" talks through gritted teeth, "shock" in a tall O.
- Blinks have a half-closed frame either side; the head lifts slightly on stressed syllables.
So pick moods for each line: shock and angry now read from across the room.

## New-viewer clarity (2026-12-06; see the NEW VIEWER CLARITY rule)
- series.json `strap` ("2 ROOMMATES · 1 MISSING RULE BOOK · {days} DAYS LEFT") shows as a small green line under the watermark on the hook frames ({days} = the number in the first status chip). A script can override it with top-level `strap`.
- Every character's first spoken line in an episode shows a name + role tag above the captions ("CLYDE · HIS BEST FRIEND") from `characters[who].tag`. Tags are queued so two never show at once. A cast `intro` replaces the tag for brand-new characters.

## Story-craft tools (2026-12-07; see the STORY CRAFT rule)
- Automatic reaction cutaway: on a spoken line of 2.6 s or more with 2+ characters in the shot, the camera cuts to the nearest listener for 0.7 s around the middle of the line (a neutral listener gets a side-eye); the voice carries on. Line option `cut`: false (off), "who" (choose the listener), or {"who": "clyde", "mood": "shock"}; a string or dict also forces a cut on short lines.
- Line option `hush`: true (0.5 s) or seconds: dead silence before the line, music out, camera holds the wide group reaction. Use once per episode, right before the biggest punchline.
- Night scenes: the painted background is left as it was; only the light used to relight the cast follows the night (backgrounds stay as Vincenzo approved them).

## Blending the cast into the painted backgrounds (2026-12-07; backgrounds themselves are never altered)
From breakdowns of 2D characters composited on photos (a gnome series at 98x its creator's median, a 2D skateboard cockroach on real footage at 339x) and a stick-figure skit (1.4M):
- Cast shadow: on painted sets with the feet in frame, each character throws a soft shadow across the ground, away from the painting's key light, fading with distance.
- Spray in front: at the Falls the mist drifts over the cast too, not only behind them.
- Aerial perspective: wide shots get a 5% breath of the painting's colour over the cast.
- Background people on painted sets: half the colour, the painting's light and softer edges, always solid (never see-through).
- Shock take: 2-frame squash, a tall stretch held about 0.35 s while shaking, then a settle.

## The Prof (2026-12-07)
- Character "prof" (THE PROF, Bucket Hat Guy: orange bucket hat, green shirt, glasses, grey beard), voice bm_fable, tag 'wrote the rule book'. Drawn in 2D like everyone else.

## Painting a new location (automated; 2026-12-07)
Do this in the daily run before a new main location is first used (one per run at most, about 22 vidIQ credits):
1. vidiq_image_generate, aspectRatio 9:16, one image. Prompt pattern (keep the style words exactly so every location matches):
   "Vertical 9:16 semi-realistic painted background plate for a 2D cartoon series, matching a warm cinematic painterly style: <the place, specific and recognisable>. <Foreground ground surface> in the foreground (ground line at about 70% of the image height), <3-5 local landmarks and props>, <light: time of day and the side it comes from>. Empty scene, no people, no text, no logos, no brand names. Rich detail, soft depth, lightly painted, like a high-quality animated film background."
2. Poll vidiq_job_poll until it is completed. The image host refuses downloads from the shell (403), so open its imageUrl in the cloud browser (mcp__remote-browser__*): browser_resize 1203x992, browser_navigate to the URL, browser_click the image (zooms to 1152x2048), then press Home, take a screenshot, press PageDown, take a screenshot, press End, take a screenshot.
3. python3 assets/bg/stitch.py assets/bg/<set>.jpg <top shot> <middle shot> <bottom shot> (file paths, or unique parts of the screenshot file names). It must print (2048, 1152, 3) and two match scores of 0.99 or more; otherwise re-take the screenshots.
4. Look at the stitched image (no people, no text, ground at about 70%). Register the set in show.py if it is new: BUILDERS["<set>"] = a similar code-drawn fallback, and add it to OUTDOOR_SETS and to the outdoors tuple in extras() if it is outdoors. Add it to this file's painted list and to the PAINTED LOCATIONS rule in series.json.
5. Render 2 stills on it (python3 show.py still N <t>) and check the cast stands on the ground, before rendering the episode.
If generation or the browser fails, use the code-drawn set for that episode and say so in the summary; try again next run.

## Bro-tag craft (2026-12-29; see the BRO-TAG CRAFT rule)
- Top-level script field `tagfriend` (30 characters max, e.g. `"tagfriend": "TAG YOUR CLYDE"`): a white pill above the end question, 0.6 s into the end card. Use it every episode, naming the kind of friend from tonight's story; the caption ends with the same tag line before the hashtags.
- The last spoken line echoes the first line with a twist (callback), so the ending lands and invites a rewatch.

## Proverb season (from Ep 51; see the PROVERB SEASON rule)
- Each episode's lesson is one English proverb from data/proverbs.json, acted out unknowingly by Clyde or a stranger; Cenzo names it word-for-word at the rule beat and translates it into a modern punchline.
- Script field `proverb`: the full proverb. The rule card shows its shortest form. Log every proverb used in data/proverbs.json `used` so none repeats.
- Film tools (2027-01-01): shot `"letterbox": true` (movie bars slide in); shot `"skip": "NEXT DAY"` (1.5 s sun-and-moon time skip over the shot, clock ticks); line option `"flood": "$50"` (the word multiplies across the screen while the line plays); line option `"thud": true` (music cuts and one heavy hit on this line, for the proverb reveal); shot `"moral": ["LINE 1", "LINE 2"]` (after the rule card: dark card, the lines land one after the other). Proverb episodes may run up to 35.0 s.
- Outfits (2027-01-01): top-level `"outfits": {"cenzo": {"top": [b,g,r], "pants": [...], "gear": [...], "fur": [...], "accent": [...]}, "clyde": {...}}` dresses each lead for the whole episode (WARDROBE rule).
- Concept labels: cast `"label": "GREED"` now stays on screen for the whole shot as a white pill, bigger on the speaker (CONCEPT LABELS rule).
- Bro moments (2027-01-01): shot `"weather": "snow" | "rain" | "blizzard"` (particles over the shot, painting untouched); poses `"reach"` and `"hang"`; line option `"glow": "clyde"` (light bloom and ring on that character, follows the camera).
- Framewise tools (2027-01-02): line option `"stamp": "OUT OF MONEY"` (1-3 word slam card on that line, with a hit); shot field `"insert": "grip"` or `"fistbump"` (1-second macro close-up of hands meeting in a glow on a dark field; keep the shot to one short line or a beat). See the FRAMEWISE CRAFT rule.
- Premise badge (2027-01-02): top-level `"badge": "That one friend who never pays back"` (max 40 characters) shows in a white box under the status chips for the whole episode after the hook (HUMOR ANIMATIONS CRAFT rule).
