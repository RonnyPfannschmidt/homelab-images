# Palladium Heroes

A single-player superhero pack for Minecraft **1.20.1 on Fabric**, written as a
[packwiz](https://packwiz.infra.link/) pack in `pack/`. It replaces the
*Official HeroPack-Verse SuperHeroes Server* pack, which is stuck on 1.7.10
because the mod it is built on, Fisk's Superheroes, has never been released
for anything newer.

## Where it comes from

SymbioteSpidey wrote the HeroPacks behind HeroPack-Verse. Since then he has
moved to [Palladium](https://modrinth.com/mod/threetag-palladium), and his
[Palladium SuperHeroes Server](https://modrinth.com/modpack/palladium-superheroes-server)
pack is the successor. This pack starts from that pack's version **2.2.6**
(2026-12-17), so it inherits a mod set the upstream author has run together.

Every Modrinth file that 2.2.6 lists is pinned here to the same version, with
these changes:

| | |
|---|---|
| removed | `bisect-mod` (a hosting advert), `lmft` (server-only) |
| added | [FSang18's Heroes](https://modrinth.com/mod/fsang18s-heropack) 12.5.8, as a Palladium addon pack under `addonpacks/` rather than a mod: since 12.x it is published for Forge only, but the jar holds no code, and Palladium's own addon pack loader reads it on Fabric. The last Fabric build, 10.1.1, crashes Palladium 4.5.10 at startup, because its wizard villager trades write item NBT as a string where Palladium expects a JSON object |
| re-sourced | 2.2.6 bundles 19 jars inside the `.mrpack` instead of linking them. Where Modrinth has the same mod for Fabric 1.20.1, it is linked here: GeckoLib 4.8.4, TerraBlender 3.0.1.10, Clumps 12.0.0.4, Keybind Fix 1.0.0, Omni Extras 1.0.7.3 (exact versions), plus Let's Do API 1.2.14 (upstream bundles 1.2.15), Naturalist 5.0pre4 (pre5), Simian's Pack 1.1.4 (1.1.5-hotfix), Doggy Talents Next 1.18.32 (1.18.46) and When Dungeons Arise 2.1.57 (2.1.58) |
| dropped | the bundled jars with no Fabric 1.20.1 release on Modrinth: SecurityCraft, Sky Villages, MrCrayfish's Refurbished Furniture and Framework, Female Plastic Surgery, XL Packets, Osmosian Evolution, Pinnacle of Evolution 3.2, and the DTN Community Skin Expansion |
| not carried | upstream's `config/` overrides (14 MB), `options.txt` and `servers.dat`. Every mod runs on its own defaults |

Every mod is marked `side = "both"`. In single player, the world runs inside
the client, so the world-generation mods that upstream ships server-only (the
YUNG's structures, Dungeons Arise Seven Seas) have to be installed on the client.

## Install it

**ATLauncher or Prism Launcher, from GitHub.** Every change on `main` is
exported by `.github/workflows/modpacks.yml` to one fixed URL:

    https://github.com/RonnyPfannschmidt/homelab-images/releases/download/modpack-palladium-heroes/palladium-heroes.mrpack

In ATLauncher that is *Instances → Import → URL*; in Prism, *Add Instance →
Import*. Neither launcher updates an imported `.mrpack` in place: to update,
import again as a new instance and move `saves/` across. ATLauncher has no
command-line import.

To build one locally instead: `cd pack && packwiz modrinth export`.

**Prism Launcher, tracking this repository.** Create a Fabric 1.20.1 instance
with loader 0.19.5, drop
[packwiz-installer-bootstrap.jar](https://github.com/packwiz/packwiz-installer-bootstrap/releases)
into the instance's `.minecraft/`, and set the instance's pre-launch command to:

```sh
"$INST_JAVA" -jar packwiz-installer-bootstrap.jar https://raw.githubusercontent.com/RonnyPfannschmidt/homelab-images/main/modpacks/palladium-heroes/pack/pack.toml
```

The instance then follows `main` on every launch.

Give the game at least 6 GB of RAM. It runs about 145 mods.

## Changing it

`packwiz` owns the formatting of `pack/`. Edit through it, then `packwiz
refresh`; pre-commit's whitespace fixers are excluded from the tree, and
`testing/test_modpacks.py` checks that the recorded hashes still match.

## What has been checked

- Every mod's `fabric.mod.json` `depends` entry is satisfied by another mod in
  the pack, including mods nested inside other jars.
- Fabric Loader is 0.19.5 because JEI 15.75.0.244 requires at least 0.19.4.
  TaCZ Refabricated and SimpleBedrockModel need 0.17.2, and Palladium and
  Foi1y's Lanterns need 0.18.2. The first ATLauncher launch on 0.16.14 stopped
  with "Incompatible mods found!" (2026-12-18). The earlier check above
  compared mod ids, not the loader's version range.
- Started on ATLauncher 3.4.40.4 in the Olares Steam Headless app
  (2026-12-18): it reaches the title screen and loads a world. Some of FSang18's
  12.5.8 KubeJS scripts use Forge-only events, so a few of its powers may not
  work on Fabric. None of them were tried in game.
