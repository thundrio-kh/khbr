from khbr.KH2.AssetGenerator import AssetGenerator
from khbr.KH2.CutsceneRemover import CutsceneRemover
from khbr.KH2.ModWriter import ModWriter
from khbr.KH2.schemas.enemyseed import EnemySeed
from khbr.textutils import create_spoiler_text
from khbr._config import DIAGNOSTICS
from khbr.randutils import pickbossmapping, pickenemymapping, log_output, read_override
from khbr.KH2.EnemyManager import EnemyManager
from khbr.KH2.LocationManager import LocationManager
from khbr.KH2.MissionManager import MissionManager
from khbr.KH2.SpawnManager import SpawnManager
from khbr.KH2.schemas.random_config import RandomConfig
import khbr
import os, time
class KingdomHearts2:
    def __init__(self):
        self.schemaversion = "02"
        self.spoilers = {"enemy": {}, "boss": {}}
        self.name = "kh2"
        self.memory_expansion = False
        self.datalocation = os.path.join(os.path.dirname(__file__), "data")
        self.enemy_manager = EnemyManager(self.datalocation)
        self.location_manager = LocationManager(self.datalocation)
        self.spawn_manager = SpawnManager()
        self.mission_manager = MissionManager(self.datalocation)

    def get_options(self):
        # Might want to define valid predicates at some point, as certain combinations can't be selected together
        return {
            "enemy": {"display_name": "Enemy Randomization Mode", "description": "Select if and how the enemies should be randomized. Available choices: One-to-One replacement ie all Shadows become Dusks. One-to-One per room: One-to-One but every room is rerandomized (so Shadows in BC Parlor might be Icy Cubes, but in LOD Cave they might be Firey Globes). Wild: every enemy entity in the game is completely randomized, but due to memory constraints no room can have more than 13 unique enemy types. If a selected enemy is filled in this setting is ignored and (almost) every enemy will become that enemy.",
                                    "type": "enemy", "possible_values": ["Disabled", "One to One", "One to One Per Room", "Wild"], "hidden_values": []},
            "selected_enemy": {"display_name": "Selected Enemy", "description": "Replaces every enemy with the selected enemy. Depending on the enemy this may not generate a completable seed. This value is ignored if enemy randomization mode is not 'Selected Enemy'",
                                "type": "enemy", "possible_values": [None] + sorted(self.get_valid_enemies()), "hidden_values": []},
            "nightmare_enemies": {"display_name": "Nightmare Enemies", "description": "Replaces enemies using only the most difficult enemies in the game.",
                                "type": "enemy", "possible_values": [False, True], "hidden_values": []},
            "separate_nobodys": {"display_name": "Randomize Nobodies separately", "description": "Treats Nobodies as a separate type of enemy, so they are only randomized among themselves.", 
                                 "type": "enemy", "possible_values": [False, True], "hidden_values": []},
            "other_enemies": {"display_name": "Randomize misc enemies as Heartless", "description": "Enables and randomizes the following enemies as if they were heartless: Pirates, Bulky Vendors, Bees",
                                "type": "enemy", "possible_values": [False, True], "hidden_values": []},  
            "combine_enemy_sizes": {"display_name": "Combine Enemy Sizes (Unstable/PC Only)", "description": "Normally small enemies are randomized separately from big enemies to prevent crashing. On PC it is less likely to crash, so this option is to combine them (EXPERIMENTAL MAY CAUSE BAD CRASHES)",
                                 "type": "enemy", "possible_values": [False, True], "hidden_values": [], "experimental": True},
            "combine_melee_ranged": {"display_name": "Combine Melee and Ranged enemies (Unstable/PC Only)", "description": "Normally ranged and melee enemies are randomized separate from each other, both for difficulty and to reduce crashing. On PC it is less likely to crash, so this option will combine them (EXPERIMENTAL MAY CAUSE BAD CRASHES)",
                                 "type": "enemy", "possible_values": [False, True], "hidden_values": [], "experimental": True},

            "boss": {"display_name": "Boss Randomization Mode", "description": "Select if and how the bosses should be randomized. Available choices: One-to-One replacement just shuffles around where the bosses are located, but each boss is still present (some bosses may be excluded from the randomization). Wild will randomly pick an available boss for every location, meaning some bosses can be seen more than once, and some may never be seen. If a selected boss is filled in this setting is ignored and (almost) every boss will become that boss.",
                                "type": "boss", "possible_values": ["Disabled", "One to One", "Wild"], "hidden_values": []},
            "selected_boss": {"display_name": "Selected Boss", "description": "Replaces every boss possible with the selected boss. Depending on the boss this may not generate a completable seed. This value is ignored if boss mode is not 'Selected Boss'",
                                "type": "boss", "possible_values": [None] + sorted(self.get_valid_bosses()), "hidden_values": []},
            "nightmare_bosses": {"display_name": "Nightmare Bosses", "description": "Replaces bosses using only the most difficult bosses in the game. Forces Boss Randomization Mode to be 'Wild'",
                                "type": "boss", "possible_values": [False, True], "hidden_values": []},
            "bosses_replace_enemies": {"display_name": "Bosses Can Replace Enemies (Unstable/PC only)", "description": "Replaces 0.5 percent of enemies in the game with a random boss. Should not put more than one boss as enemy in a single room, due to memory concerns. This option is intended for PC use only.",
                    "type": "boss", "possible_values": [False, True], "hidden_values": [], "experimental": True},
            "cups_bosses": {"display_name": "Randomize Cups Bosses", "description": "Include the coliseum bosses in the randomization pool",
                                "type": "boss", "possible_values": [True, False], "hidden_values": []},
            "data_bosses": {"display_name": "Randomize Data Bosses", "description": "Include the Data versions of organization members in the pool",
                                "type": "boss", "possible_values": [False, True], "hidden_values": []},      
            "gimmick_bosses": {"display_name": "Allow more risky replacements (PC Only)", "description": "Allow a set of banned replacements that may be end up being exceedingly difficult/tedious, or that can softlock/crash in certain cases.\nExample: Allows Sephiroth to replace Blizzard or Volcano Lord.\nWhen using this option it is useful to be aware of the major known issues (https://github.com/thundrio-kh/khbr/blob/master/KNOWN_ISSUES).",
                                "type": "boss", "possible_values": [False, True], "hidden_values": []},
            "sephiroth": {"display_name": "Randomize Sephiroth", "description": "Include Sephiroth in the boss randomization pool",
                                "type": "boss", "possible_values": [False, True], "hidden_values": []},
            "terra": {"display_name": "Randomize Lingering Will", "description": "Include Lingering Will in the boss randomization pool",
                                "type": "boss", "possible_values": [False, True], "hidden_values": []},
            # "lua_bosses": {"display_name": "Advanced Boss Replacements (Must setup LuaBackend hook)", "description": "Takes advantage of Lua scripting and other methods to include bosses that are more difficult to randomize (ex: Final Xemnas). Generates a lua script that must be loaded via ModManager.",
            #                     "type": "boss", "possible_values": [False, True], "hidden_values": []},
            "mickey_rule": {"display_name": "Mickey Appearance Settings", "description": "Choose when Mickey appears. Options are 'follow', where Mickey appears for the same bosses as in the vanilla game, regardless of their location. 'stay', where Mickey appears in the same locations as in the vanilla game, regardless of the location. 'all', Mickey will appear for every boss in the game, regardless of if Mickey normally apepars there. 'none', Mickey will never appear. 'stay' and 'all' have potential to make boss fights less stable on PS2",
                                "type": "boss", "possible_values": ["follow", "stay", "all", 'none'], "hidden_values": []},
            "scale_boss_stats": {"display_name": "Scale HP to Original Boss", "description": "Attempts to force bosses level/HP to the scale of the boss it is replacing, if boss mode is wild, this will pick one of the bosses being replaced as the 'source' for stats. When turned off uses the games scaling which is partially based on the battle level of the world except for Datas/Terra which are always level 99.",
                                "type": "boss", "possible_values": [True, False], "hidden_values": []},

            
            "override_locations": {"display_name": "Override Locations YAML File", "description": "A local override_locations.yaml file that overrides (THE LOCATIONS)",
                                "type": "override", "possible_values": [], "hidden_values": []},
            "override_enemies": {"display_name": "Override Enemies YAML File", "description": "A local override_enemies.yaml file that overrides (THE ENEMIES)",
                                "type": "override", "possible_values": [], "hidden_values": []},
            "override_location_ard_map": {"display_name": "Override Location ARD Map JSON File", "description": "A local override_location-ard-map.json file that overrides (THE LOCATION ARD MAP)",
                                "type": "override", "possible_values": [], "hidden_values": []},
        }
    def get_hidden_options(self):
        # Options that are options but should not show up in the autogenerated UI in the generator
        return {
            "memory_expansion": {"display_name": "Use Expanded Memory", "description": "The PS2 version of the game has more limited enemy randomization capabilities. Turn this option on if playing on PC to remove these constraints.",
                                "possible_values": [False, True], "hidden_values": []},
           
            # used by boss rush
            "always_set_retry": {"display_name": "Always Set Retry", "description": "Sets the MSN byte to always retry failed mission.",
                                "possible_values": [False, True], "hidden_values": []},
            # utility mod options
            "remove_damage_cap": {"display_name": "Remove Damage Cap", "description": "Removes the damage cap for all enemies in the game.",
                                "possible_values": [], "hidden_values": [False, True]},
            "cups_give_xp": {"display_name": "Cups give XP", "description": "You will now gain XP and Form XP for killing enemies in the Olympus cups.",
                                "possible_values": [], "hidden_values": [False, True]},
            "retry_data_final_xemnas": {"display_name": "Retry Data Final Xemnas", "description": "If you die to Data Final Xemnas, continue will put you right back into the fight, instead of having to fight Data Xemnas I again (warning will be a softlock if you are unable to beat Final Xemnas)",
                                "possible_values": [], "hidden_values": [False, True]},
            "retry_dark_thorn": {"display_name": "Retry Dark Thorn", "description": "If you die to Dark Thorn, continue will put you right back into the fight, instead of having to fight Shadow Stalker again (warning will be a softlock if you are unable to beat Shadow Stalker)",
                                "possible_values": [], "hidden_values": [False, True]},
            "remove_cutscenes": {"display_name": "Remove Cutscenes", "description": "Removes almost all cutscenes from the game.",
                                "possible_values": [], "hidden_values": [False, True]},
            "revenge_limit_rando": {"display_name": "Revenge Limit Randomizer", "description": "Randomizes the revenge value limit of each enemy/boss in the game that has a revenge limit set. Can be either set to 0, set to basically infinity, randomly swapped, or set to a random value between 0 and 200",
                                "possible_values": [], "hidden_values": ["Vanilla", "Set 0", "Set Infinity", "Random Swap", "Random Values"]},
            "costume_rando": {"display_name": "Costume Randomizer (Beta)", "description": "Randomizes the different costumes that Sora/Donald/Goofy switch between in the different worlds (IE Space Paranoids could now be default sora, while anywhere default sora is used could be Christmas Town Sora",
                                "possible_values": [], "hidden_values": [False, True]},
            "party_member_rando": {"display_name": "Party Member Randomizer (Beta)", "description": "Randomizes the World Character party member in each world.",
                                "possible_values": [], "hidden_values": [False, True]},

            "apply_form_movement": {"display_name": "Apply Shans form movement", "description": "Apply Shans form movement msets to allow forms to jump infinitely without tposing",
                                "possible_values": [], "hidden_values": [True, True]},
            "apply_better_stt": {"display_name": "Apply Better STT", "description": "Applies Better STT mod.",
                                "possible_values": [], "hidden_values": [False, True]},
            "force_boss_story_levels": {"display_name": "Force Boss Story Levels", "description": "Forces battle levels for boss rooms to be the same as the game. Used primarily by Boss Rush.",
                                "possible_values": [], "hidden_values": [False, True]},
            "is_boss_rush": {"display_name": "Is Boss Rush", "description": "Flag to set when the randomization is used for boss rush.",
                                "possible_values": [], "hidden_values": [False, True]}
        }

    def get_valid_enemies(self):
        return self.enemy_manager.get_valid_enemies()
    def get_valid_bosses(self):
        return self.enemy_manager.get_valid_bosses()

    @staticmethod
    def get_utility_mods(options):
        utility_mods = []
        # This lua mod causes some unintentional negative side effects, so it is disabled for now
        #if True: # Really should be based on a hidden option, but not for now
        #    utility_mods.append("animation_fix")
        if options.get("remove_damage_cap"):
            utility_mods.append("remove_damage_cap")
        if options.get("cups_give_xp"):
            utility_mods.append("cups_give_xp")
        if options.get("retry_data_final_xemnas"):
            utility_mods.append("retry_data_final_xemnas")
        if options.get("retry_dark_thorn"):
            utility_mods.append("retry_dark_thorn")
        if options.get("costume_rando"):
            utility_mods.append("costume_rando")
        if options.get("party_member_rando"):
            utility_mods.append("party_member_rando")
        if True or options.get("apply_form_movement"): # For now at least this is always going to be true
            utility_mods.append("apply_form_movement")
        if options.get("apply_better_stt"):
            utility_mods.append("apply_better_stt")
        if options.get("force_boss_story_levels"):
            utility_mods.append("force_boss_story_levels")
        if options.get("is_boss_rush"):
            utility_mods.append("is_boss_rush")
        rmcs = options.get("remove_cutscenes", "Disabled")
        if rmcs and rmcs != "Disabled":
            utility_mods.append("remove_cutscenes{}".format(options.get("remove_cutscenes")))
        rvlr = options.get("revenge_limit_rando", "Vanilla")
        if rvlr and rvlr != "Vanilla":
            utility_mods.append("revenge_limit_rando{}".format(options.get("revenge_limit_rando")))
        return utility_mods

    def perform_randomization(self, options, seed=None):
        log_output("KHBR Version: {}".format('4.1.2'))
        log_output("Enemy Seed: {}".format(seed), log_level=0)
        if DIAGNOSTICS:
            start_time = time.time()
            log_output("Starting Randomization: {}".format(options), log_level=0)

        enemymode = options.get("enemy", 'Disabled') if not options.get("selected_enemy") else options.get("selected_enemy")
        bossmode = options.get("boss", "Disabled") if not options.get("selected_boss") else options.get("selected_boss")
        nightmare_bosses = options.get("nightmare_bosses")
        memory_expansion = options.get("memory_expansion")
        if enemymode == "Wild" and not memory_expansion:
            raise Exception("Wild enemy mode only works on PC due to memory constraints on the PS2 version.")
        
        override_location_map = read_override("location-ard-map.json")
        self.location_manager.update_locmap(override_location_map)
        override_locations = read_override("locations.yaml")
        self.location_manager.update_locations(override_locations)
        override_enemies = read_override("enemies.yaml")
        self.enemy_manager.set_enemies(memory_expansion, override=override_enemies)

        config = RandomConfig(
            memory_expansion = memory_expansion,
            utility_mods = self.get_utility_mods(options),
            scale_boss = options.get("scale_boss_stats", True),

            enemymode = enemymode,
            enemies = self.enemy_manager.get_enemies(options) if enemymode != 'Disabled' else {},
            combine_enemy_sizes = options.get("combine_enemy_sizes"),
            combine_melee_ranged = options.get("combine_melee_ranged"),
            separate_nobodys = options.get("separate_nobodys"),
            other_enemies = options.get("other_enemies"),
            nightmare_enemies = options.get("nightmare_enemies"),

            bossmode = bossmode,
            nightmare_bosses = nightmare_bosses,
            duplicate_bosses = nightmare_bosses or bossmode in ["Wild", "Selected Boss"],
            
            boss_as_enemy_overrides = self.enemy_manager.get_boss_as_enemy_list() if options.get("bosses_replace_enemies") else [],
            bosses = self.enemy_manager.get_boss_list(options) if bossmode != 'Disabled' else {},
            bosses_replace_enemies = options.get("bosses_replace_enemies"),

            mickey_rule = options.get("mickey_rule"),
            always_set_retry = options.get("always_set_retry")
        )
        if options.get("selected_enemy"):
            config.selected_enemy = options["selected_enemy"]
        if options.get("selected_boss"):
            config.selected_boss = options["selected_boss"]

        rand_seed = EnemySeed(config=config)
        if bossmode or enemymode:
            self.create_seed(rand_seed)

        if config.utility_mods:
            if "cups_give_xp" in config.utility_mods:
                rand_seed.add_xp_for_cups()
                config.utility_mods.remove("cups_give_xp")
            rand_seed.utility_mods = config.utility_mods

        retry_dfx = "retry_data_final_xemnas" in config.utility_mods
        rand_seed.set_data_final_xemnas_retry(retry_dfx)
        if retry_dfx:
            config.utility_mods.remove("retry_data_final_xemnas")

        retry_dt = "retry_dark_thorn" in config.utility_mods
        rand_seed.set_dark_thorn_retry(retry_dt)
        if retry_dt:
            config.utility_mods.remove("retry_dark_thorn")

        party_rando = "party_member_rando" in config.utility_mods
        if party_rando:
            tron = {'ObjectId': 863, 'Serial': 13, 'index': 'new'}
            rand_seed.add_spawn("Space Paranoids", "Central Computer Core", "b_61", "69", "new", tron)
            if not "B_EX170_LAST/b_ex.bdscript" in rand_seed.ai_mods:
                rand_seed.ai_mods["B_EX170_LAST/b_ex.bdscript"] = [{'name': 'B_EX170_LAST/b_ex.bdscript', 'type': 'obj', 'vars': {}}]
            if not "B_EX170_LAST_LV99/b_ex.bdscript" in rand_seed.ai_mods:
                rand_seed.ai_mods["B_EX170_LAST_LV99/b_ex.bdscript"] = [{'name': 'B_EX170_LAST_LV99/b_ex.bdscript', 'type': 'obj', 'vars': {}}]

        # Kind of hacky but if Other Enemies is false then the object mod for Pirate C should not be applied
        if not config.other_enemies and 1109 in rand_seed.object_map:
            del rand_seed.object_map[1109]

        rand_seed_json= rand_seed.toJson()
        if not rand_seed_json:
            raise Exception("Didn't randomize anything!")

        if seed:
            rand_seed_json["seed"] = seed

        if DIAGNOSTICS:
            end_time = time.time()
            log_output("Enemy Randomization Complete: {}s".format(end_time-start_time), log_level=0)

        return rand_seed_json

    def create_seed(self, rand_seed: EnemySeed):
            rand_seed.bossmapping = pickbossmapping(self.enemy_manager.enemy_records, rand_seed.config.bosses) if not rand_seed.config.duplicate_bosses else None
            if rand_seed.config.enemies and rand_seed.config.enemymode != "Selected Enemy":
                categorized_enemies = self.enemy_manager.categorize_enemies(rand_seed.config.enemies, combine_sizes=rand_seed.config.combine_enemy_sizes, combine_ranged=rand_seed.config.combine_melee_ranged, separate_nobodys=rand_seed.config.separate_nobodys, other_enemies=rand_seed.config.other_enemies, ispc=rand_seed.config.memory_expansion)
                rand_seed.enemymapping = pickenemymapping(self.enemy_manager.enemy_records, categorized_enemies, spoilers=self.spoilers["enemy"], nightmare=rand_seed.config.nightmare_enemies)

                # Debug print out the enemy mapping
                # for enemy in rand_seed.enemymapping:
                #     log_output(enemy+"->"+rand_seed.enemymapping[enemy])
            
            spawns = self.location_manager.locations
            for w, world in spawns.items():
                for r, room in world.items():
                    self.location_manager.update_location(room, rand_seed.config)

                    if room.get("ignored"):
                        continue
                    if rand_seed.config.enemymode == "One to One Per Room":
                        rand_seed.enemymapping = pickenemymapping(self.enemy_manager.enemy_records, categorized_enemies, spoilers=self.spoilers["enemy"], nightmare=rand_seed.config.nightmare_enemies)

                    for sp, spawnpoint in room["spawnpoints"].items():
                        rand_seed.wild_enemy_set = set()

                        counted_enemies = {} # Counts instances of each enemy in the spawn
                        # Used only in wild
                        sp_max_enemy_types = self.location_manager.get_sp_max_enemy_types(r, sp)
                        sp_for_mission = self.location_manager.get_sp_for_mission(r, sp)

                        self.location_manager.update_location(spawnpoint, rand_seed.config)
                        if spawnpoint.get("ignored"):
                            continue
                        created_enemies = [] # This is a little weird it's just for location aimods, ideally they would be done at a different level than the spawnpoint level
                        bosses_as_enemies = 0
                        for i, entities in spawnpoint["sp_ids"].items(): # Fun fact: The internal game code refers to these as "unit"s

                            # TODO might be able to make this just for entity in entities
                            for e in range(len(entities)):
                                entity = entities[e]

                                created_entity = {}
                                created_enemies.append(created_entity)

                                ignore_entity = entity.get('ignored', False)
                                if ignore_entity:
                                    continue

                                if rand_seed.config.bosses and entity["isboss"]:
                                    old_boss_object = self.enemy_manager.enemy_records[entity["name"]]
                                    old_boss_parent = self.enemy_manager.get_parent(entity["name"])
                                    if not self.spawn_manager.should_replace_boss(old_boss_object, old_boss_parent, rand_seed):
                                        continue

                                    new_boss = self.spawn_manager.get_new_boss(old_boss_object, old_boss_parent, rand_seed.config, rand_seed, self.enemy_manager.enemy_records)        
                                    if not new_boss:
                                        continue

                                    # gotta get new boss object first because the data_replacements still needs to be set if it's a same replacement
                                    new_boss_object = self.enemy_manager.get_new_boss_object(old_boss_object, new_boss, rand_seed)
                                    # Boss spoiler is set later in generateSpawns from the actual spawn file so it matches what is written
                                    self.spoilers["boss"][entity["name"]] = new_boss_object["name"]
                                    # same replacement
                                    if new_boss == old_boss_object["name"]:
                                        # still need to update msn mapping for mickey rules
                                        rand_seed.update_msn_mapping(old_boss_object, old_boss_object)

                                        if old_boss_object["name"] == "Grim Reaper II":
                                            # hack to support both one gr2 placed in world and both. ideally the ai mod should just use a different number of medals based on being in gr2's room or not
                                            rand_seed.update_aimod(old_boss_object, new_boss_object)
                                        else:
                                            # When GR II replaces itself need to remove the medals that start on the ground
                                            continue

                                    rand_seed.add_spawn(w, r, sp, i, entity, new_boss_object)
                                    rand_seed.update_seed(old_boss_object, new_boss_object, w, r, sp, i)

                                elif rand_seed.config.enemies and not entity["isboss"]:

                                    old_enemy_object = self.enemy_manager.get_enemy_object_from_entity(entity)

                                    if not self.spawn_manager.should_replace_enemy(old_enemy_object):
                                        continue

                                    new_enemy = self.spawn_manager.get_new_enemy(rand_seed, old_enemy_object, room, existing_bosses_as_enemies=bosses_as_enemies, is_mission=sp_for_mission, max_types=sp_max_enemy_types)
                                    if not new_enemy:
                                        continue
                                    if new_enemy == old_enemy_object["name"] and not entity.get("nameForReplace", "") == new_enemy:
                                        continue

                                    def _is_dataspace_fight(w,r,sp):
                                        return w == 'Space Paranoids' and r == 'Dataspace' and sp == 'b_40'      
                                    # Undead Pirate C script edits don't work for some reason... so in situations where they would be edited just switch them with Undead Pirate A
                                    if _is_dataspace_fight(w,r,sp) and "Undead Pirate C" in new_enemy:
                                        new_enemy = "Undead Pirate A"

                                    new_enemy_object = self.enemy_manager.get_new_enemy_object(new_enemy, rand_seed)

                                    if new_enemy in spawnpoint.get("limited_enemies", {}):
                                        curr_num = counted_enemies.get(new_enemy, 0)
                                        limit = spawnpoint.get("limited_enemies", {}).get(new_enemy, 10) # Reasonable default
                                        if curr_num < limit:
                                            counted_enemies[new_enemy] = curr_num + 1
                                        else:
                                            # Stop adding enemies and then add the ID for the OG to the subtract map
                                            rand_seed.add_to_subtract_map(w, r, sp, {"ObjectId": old_enemy_object["obj_id"]})
                                            continue

                                    if new_enemy_object["type"] == "boss":
                                        bosses_as_enemies += 1
                                    created_entity.update(new_enemy_object)
                                    rand_seed.add_spawn(w, r, sp, i, entity, new_enemy_object)
                                    rand_seed.update_seed(old_enemy_object, new_enemy_object, w, r, sp, i)
                        for aimod in spawnpoint.get("aimods",[]):
                            if aimod["type"] == "enemymod":
                                for m in set(o["model"] for o in created_enemies if o.get("model")):
                                    rand_seed.add_ai({"name": m, "type": "obj", "vars": aimod["vars"]})
                                continue
                            createmod=True
                            for var in aimod["vars"]:
                                varvalue = aimod["vars"][var]
                                if varvalue.startswith("$"):
                                    varargs = varvalue[1:].split(".")
                                    if varargs[0] == "enemy":
                                        if len(created_enemies) == 0 and not aimod.get("boss_msn"):
                                            createmod=False
                                            continue # hack but these types of aimods should not be created when only boss rando is run
                                        index = int(varargs[1])
                                        argument = varargs[2]
                                        enemy = created_enemies[index]
                                        if not enemy:
                                            createmod=False
                                            continue # Likely means it's vanilla
                                        aimod["vars"][var] = enemy[argument]
                            
                            if createmod:
                                rand_seed.add_ai(aimod)
        
    def generate_files(self, outdir='', randomization={}, outzip=None, spoilers=None):
        """If spoilers dict is passed, boss spoilers are rebuilt from actual spawn application so the log matches the game."""
        if DIAGNOSTICS:
            start_time = time.time()
            log_output("Starting generation of files", log_level=0)

        if outzip:
            def _writeMethod(outfn, relfn, data):
                outzip.writestr(relfn, data)
            modwriter = ModWriter(outdir, _writeMethod)
        else:
            modwriter = ModWriter(outdir)

        utility_mods = randomization.get("utility_mods", [])

        force_story_boss_levels = "force_story_boss_levels" in utility_mods
        is_boss_rush = "is_boss_rush" in utility_mods
        assetgenerator = AssetGenerator(modwriter, spawn_manager=self.spawn_manager, location_manager=self.location_manager, enemy_manager=self.enemy_manager, ispc=randomization.get("memory_expansion", False), force_story_boss_levels=force_story_boss_levels, is_boss_rush=is_boss_rush)
        

        rvlrando = None
        for mod in utility_mods:
            if mod.startswith("revenge_limit_rando"):
                rvlrando = mod.replace("revenge_limit_rando", "")

        # Some things should only be run if enemy/boss randomization is turned on
        if randomization["spawns"]:
            assetgenerator.generateObjEntry(randomization.get("object_map", {}), "apply_better_stt" in utility_mods)
            assetgenerator.generateCustomMovesets("apply_form_movement" in utility_mods, "apply_better_stt" in utility_mods)

            
        assetgenerator.generateEnmp(randomization.get("scale_map",{}), remove_damage_cap="remove_damage_cap" in utility_mods)
        rmcs = [u for u in utility_mods if u.startswith("remove_cutscenes")]
        if len(rmcs):
            cutsceneremover = CutsceneRemover(assetgenerator, mode=rmcs[0].replace("remove_cutscenes", ""))
            cutsceneremover.removeCutscenes()
        assetgenerator.generateAiMods(randomization.get("ai_mods"), rvlrando)
        lua_mods = randomization.get("lua_mods", [])
        if "animation_fix" in utility_mods and randomization.get("memory_expansion", False):
            lua_mods = lua_mods + ["notpose"]
        assetgenerator.generateLuaMods(lua_mods)
        assetgenerator.generateMsns(randomization.get("msn_map", {}), self.mission_manager.msninfo)
        # self.set_spawns() # TODO is this needed?
        assetgenerator.generateSpawns(randomization.get("spawns", ""), randomization.get("subtract_map"), spoilers=spoilers)
        
        if "apply_better_stt" in utility_mods:
            assetgenerator.generateBetterSTT()
        assetgenerator.generateCustomCmd(randomization.get("cmd_mods", {}))
        randomize_party = "party_member_rando" in utility_mods
        randomize_costumes = "costume_rando" in utility_mods
        if randomize_party or randomize_costumes:
            assetgenerator.generateCustomMemt(randomize_party, randomize_costumes)

        if DIAGNOSTICS:
            end_time = time.time()
            log_output("Files Generated: {}s".format(end_time-start_time), log_level=0)
        return assetgenerator.assets

    def generate_mod_basics(self, newname=None):
        return {"title": "KH2 Boss/Enemy Rando" if not newname else newname}
    