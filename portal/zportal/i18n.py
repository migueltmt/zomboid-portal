"""English and Spanish texts, and date/duration formatting."""
import re
from datetime import datetime, timedelta

from . import activity, config, store

LANGS = {"en": "English", "es": "Español"}

EN = {
    # layout
    "nav_label": "Main menu", "brand_sub": "Server control panel", "language": "Language", "logout": "Log out",
    "nav_dashboard": "Dashboard", "nav_players": "Players", "nav_mods": "Mods", "nav_server": "Server",
    "nav_world": "World", "nav_console": "Console & logs", "nav_backups": "Backups",
    "nav_files": "Files", "files_sub": "Open, edit, upload and download the server's files and the backups",
    "btn_new_folder": "New folder", "btn_upload": "Upload files", "btn_rename": "Rename", "btn_save": "Save",
    "col_name": "Name", "col_modified": "Modified", "files_path": "Path", "files_where": "Where",
    "files_root_server": "Server", "files_root_backups": "Backups", "files_up": "Previous folder",
    "files_items": "{n} items", "files_item": "1 item", "files_empty": "This folder is empty.",
    "files_dirs": "{n} folders", "files_dirs_1": "1 folder", "files_files": "{n} files", "files_files_1": "1 file", "files_max_upload": "uploads up to {size}",
    "files_running_warn": "The server is on. It can write its files again when it saves the world or shuts down. To change options use the Server or World pages; to move or delete parts of the world, stop it first.",
    "files_editor": "Editor", "files_content": "File contents", "files_unsaved": "Not saved",
    "files_bak_note": "Before saving, a .bak copy of the file is made. Changes apply when the server restarts.",
    "files_binary": "This is not a text file ({size}). It cannot be shown here, but you can download it.",
    "files_too_big": "This file is too big to edit here ({size}). Download it instead.",
    "files_scope": "You only see the server's folder and the backups folder. Nothing else on this computer can be reached from the portal.",
    "ask_new_folder": "New folder", "ask_new_folder_text": "It is created inside the folder you are looking at.", "ask_new_folder_ph": "Folder name",
    "btn_create": "Create", "ask_rename": "Rename", "ask_rename_text": "New name for “{name}”.",
    "ask_delete_file": "Delete {name}?", "ask_delete_file_text": "The file is deleted. This cannot be undone.",
    "ask_delete_dir_text": "The folder and everything in it are deleted. This cannot be undone.",
    "ask_leave_unsaved": "You have changes that are not saved.", "uploading": "Uploading {n} file(s)…",
    "toast_file_saved_bak": "Saved (copy kept as {bak})", "toast_folder_created": "Folder {name} created", "toast_renamed": "Now called {name}",
    "toast_deleted": "{name} deleted", "toast_uploaded": "{n} file(s) uploaded",
    "err_files_root": "Unknown place.", "err_files_path": "That path is not allowed.", "err_files_missing": "That file or folder does not exist.",
    "err_files_not_dir": "That is not a folder.", "err_files_not_file": "That is not a file.", "err_files_name": "Invalid name.",
    "err_files_exists": "There is already something called {name} here. Rename or delete it first.",
    "err_files_root_change": "The main folder cannot be renamed or deleted.", "err_files_too_big": "The text is too big to save here.",
    "err_files_none": "Choose at least one file.", "err_files_os": "The file system refused it: {error}",
    "act_file_saved": "File edited: {file}", "act_folder_created": "Folder created: {file}", "act_file_renamed": "{file} renamed to {name}",
    "act_file_deleted": "Deleted: {file}", "act_files_uploaded": "{n} file(s) uploaded to {file}",
    "close": "Close", "cancel": "Cancel", "confirm": "Confirm", "all": "All", "now": "Now", "loading": "Loading…",
    "summary": "Summary", "filter": "Filter", "server": "Server", "remove": "Remove", "saved": "Saved",
    # states
    "state_online": "Online", "state_starting": "Starting…", "state_stopped": "Stopped", "state_unknown": "No answer",
    "up_since": "Running for {time}", "stopped_hint": "The server is stopped. Start it from Backups → Server control.",
    "starting_hint": "The server is starting or not answering yet. The first start can take 5–10 minutes.",
    # dashboard
    "btn_save_world": "Save world", "btn_restart": "Restart", "btn_message_all": "Message everyone",
    "stat_online": "Players online", "stat_known": "{n} have played on this server", "stat_uptime": "Uptime",
    "stat_next_backup": "Next backup", "stat_last_backup": "Last backup", "no_backups_yet": "No backups yet.",
    "sched_off": "Automatic backups are off", "sched_at": "At {times}", "sched_every": "Every {n} hours",
    "online_players": "Players online", "see_all": "See all", "col_player": "Player", "col_joined": "Joined",
    "col_session": "This session", "col_total": "Total time", "col_actions": "Actions",
    "nobody_online": "Nobody is online right now.", "server_not_answering": "The server is not answering right now.",
    "recent_activity": "Recent activity", "no_activity": "Nothing yet. Joins, backups and changes will show up here.",
    "services": "Services", "svc_container_on": "Container running", "svc_container_off": "Container stopped",
    "svc_container_unknown": "No Docker access", "svc_rcon_ok": "RCON connected", "svc_rcon_no": "RCON not answering",
    "svc_sched_on": "Automatic backups on", "svc_sched_off": "Automatic backups off",
    "svc_pending": "{n} change(s) waiting for a restart",
    "default_passwords": "Security: {names} still has the example value from docker-compose.yml. Anyone could log into the game as admin. Change it in docker-compose.yml and run: docker compose up -d",
    "btn_kick": "Kick", "btn_ban": "Ban", "btn_unban": "Unban",
    "role_admin": "Admin", "role_moderator": "Moderator", "role_player": "Player", "role": "Role",
    # players
    "players_sub": "{on} online · {all} have played · {banned} banned", "search_player": "Search player",
    "tab_online": "Online", "tab_all": "All", "tab_staff": "Admins & mods", "tab_banned": "Banned",
    "players_list": "Players list", "col_status": "Status", "col_sessions": "Sessions", "col_last": "Last seen",
    "status_online": "Online", "status_offline": "Offline", "status_banned": "Banned", "see_player": "Show {name}",
    "no_players_match": "No players match.", "player_detail": "Player details", "pick_player": "Pick a player to see their details.",
    "first_seen": "First seen", "avg_session": "Average session", "last_sessions": "Recent sessions",
    "no_sessions": "No sessions recorded yet.",
    "players_note": "Play time is counted by the portal from the moment it was installed, checking every 30 seconds.",
    # mods
    "mods_sub": "{n} mods installed · {on} active · mods download when the server restarts",
    "btn_check_updates": "Check for updates", "btn_apply_restart": "Apply & restart",
    "mods_need_self_managed": "SELF_MANAGED_MODS is not \"true\" on the game container, so it will erase the mod list on every start. Use the docker-compose.yml from the project.",
    "mods_pending": "There are mod changes not applied yet. They apply when the server restarts.",
    "add_mod": "Add a mod", "mod_link": "Workshop link or number", "mod_link_ph": "Paste a Steam Workshop link or its number",
    "btn_search": "Search", "mod_searching": "Searching the Steam Workshop…", "mod_ids_found": "Mod IDs found on the Workshop page",
    "mod_no_ids": "The Workshop page does not list its Mod ID. Find it in the mod's description and type it here.",
    "mod_manual_ids": "Mod ID(s), separated by ;", "btn_add_to_server": "Add to server",
    "how_it_works": "How it works", "mods_step1": "Paste the link of a Steam Workshop mod and press Search.",
    "mods_step2": "The portal reads its name and Mod IDs, and warns you if it is not made for Build 42.",
    "mods_step3": "Press Apply & restart: the server downloads the mods. A new mod may need a second restart.", "mods_step4": "Players download them automatically when they join.",
    "mods_backup_note": "A backup is made automatically before applying, in case a mod causes trouble.",
    "installed_mods": "Installed mods", "mods_order_hint": "Use the arrows to change the load order", "server_build": "server build {b}",
    "mods_b41_warning": "Some mods are made only for Build 41. Turning them on can stop the server from starting.",
    "col_order": "Order", "col_mod": "Mod", "col_mod_id": "Mod ID", "col_version": "Version", "col_active": "Active",
    "move_up": "Move up", "move_down": "Move down", "tag_new": "NEW", "map": "Map", "only_b41": "Build 41 only",
    "no_mods": "No mods installed. Add one above.", "compat_b42": "Build 42", "compat_unknown": "Build unknown",
    "has_map": "Map: {name}", "no_map": "No map", "already_installed": "Already installed",
    # options
    "server_sub": "Options from {file} · every change is saved right away", "world_sub": "World rules from {file} · some only affect areas nobody has visited yet",
    "search_option": "Search option", "search_option_ph_server": "Search option… (pvp, chat, safehouse)",
    "search_option_ph_world": "Search rule… (zombies, loot, power)",
    "no_file_yet": "{file} does not exist yet. The server creates it the first time it starts: come back in a few minutes.",
    "pending_changes": "{n} change(s) saved · they apply when the server restarts.", "btn_undo": "Undo", "btn_restart_now": "Restart now",
    "changed": "CHANGED", "protected": "Protected", "no_options_match": "No option matches.",
    "edit_whole_file": "Edit the whole file", "edit_whole_file_hint": "Advanced. A copy (.bak) of the file is kept before saving.",
    "btn_save_file": "Save file",
    "group_access": "Access", "group_gameplay": "Gameplay", "group_chat": "Chat & voice", "group_safehouse": "Safehouses & factions",
    "group_advanced": "Advanced", "group_zombies": "Zombies", "group_resources": "Resources & progress", "group_time": "Time",
    "group_character": "Character & map", "group_vehicles": "Vehicles", "group_other": "Other",
    "lock_rcon": "The portal uses it to talk to the server. It is set in docker-compose.yml.",
    "lock_compose": "Set by docker-compose.yml.", "lock_mods": "Managed from the Mods page.",
    # console
    "console_sub": "Send commands to the server and watch what happens live", "btn_download_log": "Download log",
    "console": "Console", "command": "Command", "command_ph": "Type a command… (help lists them)", "btn_run": "Run",
    "quick": "Quick", "quick_msg": "Restart in 10 minutes", "console_empty": "Command answers appear here.",
    "server_logs": "Server log", "f_conn": "Connections", "f_warn": "Warnings", "f_err": "Errors", "hide_spam": "Hide noise",
    "live": "Live", "lv_conn": "CONNECT", "lv_warn": "WARN", "lv_err": "ERROR", "no_log_lines": "Nothing to show with this filter.",
    "log_foot": "Showing {n} lines · {spam} noisy lines hidden", "log_foot1": "Showing 1 line · {spam} noisy lines hidden",
    "ctr_on": "Running", "ctr_off": "Stopped", "ctr_unknown": "Unknown", "live_on": "updates by itself", "live_off": "paused",
    # backups
    "backups_sub": "Copies of the world, the settings and the player accounts", "btn_backup_now": "Back up now",
    "stat_saved_backups": "Saved backups", "in_total": "{size} in total", "stat_free_space": "Free disk space", "pct_free": "{n}% of the disk is free",
    "ready_to_restore": "Ready to restore", "no_docker": "No Docker access",
    "auto_backups": "Automatic backups", "frequency": "Frequency", "frequency_hint": "Every few hours, or at fixed times.",
    "every_n_hours": "Every N hours", "fixed_times": "Fixed times", "every": "Every", "every_hint": "Hours between one backup and the next.",
    "hours": "hours", "at_times": "At these times", "at_times_hint": "Server time zone, separated by commas.",
    "keep_auto": "Keep automatic backups", "keep_hint": "The oldest ones are deleted by themselves. 0 = no limit.",
    "keep_manual": "Keep manual backups", "keep_safety": "Keep safety backups", "keep_zero": "0 = no limit.",
    "announce": "Warn players in the game", "announce_hint": "A chat message before each automatic backup.",
    "server_control": "Server control",
    "server_control_hint": "Stop saves the world before shutting down. Restoring a backup stops and starts the server by itself.",
    "btn_stop": "Stop", "btn_start": "Start",
    "no_docker_hint": "The portal cannot reach the docker guard, so it cannot stop or start the server.",
    "saved_backups": "Saved backups", "kind_auto_pl": "Automatic", "kind_manual_pl": "Manual", "kind_safety_pl": "Safety",
    "kind_auto": "Automatic", "kind_manual": "Manual", "kind_safety": "Safety",
    "col_date": "Date", "col_type": "Type", "col_note": "Note", "col_size": "Size", "btn_download": "Download",
    "btn_restore": "Restore", "btn_delete": "Delete", "other_server": "from another server: {name}",
    "no_backups_kind": "No backups of this type.",
    # auth
    "login_title": "Log in", "password": "Password", "btn_login": "Log in",
    "login_hint": "Use it only on your home network (or a VPN such as Tailscale).",
    "login_wrong": "Wrong password.", "login_left": "{n} tries left.", "login_locked": "Too many failed tries. Wait {n} minutes.",
    "setup_title": "Create the portal password",
    "setup_hint": "Welcome! This is the first time the portal opens. Choose the password you will use to log in (10 characters or more).",
    "new_password": "New password", "repeat_password": "Repeat the password", "btn_create_password": "Create password and enter",
    "setup_short": "Use at least {n} characters.", "setup_mismatch": "The two passwords are different.",
    # JS: dialogs and toasts
    "err_network": "Cannot reach the portal. Is it running?", "err_generic": "Something went wrong.",
    "type_to_confirm": "Type {word} to confirm", "job_running": "Running…", "job_finished": "Finished", "job_failed": "Failed",
    "ask_restart": "Restart the server?", "ask_restart_text": "The world is saved and everyone is disconnected. It is back online in 1–5 minutes.",
    "ask_stop": "Stop the server?", "ask_stop_text": "The world is saved and everyone is disconnected. It stays off until you press Start.",
    "ask_kick": "Kick {name}?", "ask_kick_text": "They are disconnected. They can join again.",
    "ask_ban": "Ban {name}?", "ask_ban_text": "They are disconnected and cannot join again until you unban them in Players.",
    "ask_message_text": "It appears in the chat of every connected player.", "ask_message_ph": "e.g. Restart in 10 minutes", "btn_send": "Send",
    "err_empty_message": "Write a message first.", "err_empty_command": "Type a command.",
    "ask_save_file": "Save the whole file?", "ask_save_file_text": "A copy of the current file is kept as .bak. Changes apply when the server restarts.",
    "mod_paste_first": "Paste a Workshop link first.", "mod_pick_id": "Choose at least one Mod ID.",
    "ask_b41_mod": "This mod is for Build 41", "ask_b41_mod_text": "On a Build 42 server it can stop the server from starting or kick players when they join.",
    "btn_add_anyway": "Add anyway", "btn_enable_anyway": "Turn on anyway",
    "ask_remove_mod": "Remove {title}?", "ask_remove_mod_text": "It is removed from the server when you apply. Items from this mod may disappear from the world.",
    "checking_updates": "Checking the Workshop…",
    "ask_apply_mods": "Apply mods and restart?", "ask_apply_mods_text": "1. A backup of the world is made.\n2. The mod list is written to the server settings.\n3. The server restarts and downloads the mods. New mods may only finish installing on the second start, so if one is missing, restart once more.",
    "ask_backup_text": "The world is saved and copied into a .zip. The server does not need to stop.",
    "ask_backup_ph": "Optional note (e.g. before adding mods)", "btn_create_backup": "Create backup",
    "restore_word": "RESTORE", "ask_restore": "Restore the backup from {when}?",
    "ask_restore_text": "1. The world is saved and the server stops.\n2. A safety backup of the current state is made.\n3. The world, settings and accounts are replaced.\n4. The server starts again.\n\nWhat was played after that backup is lost (it stays in the safety backup).",
    "ask_delete_backup": "Delete this backup?", "ask_delete_backup_text": "Backup from {when}. It is deleted for good.",
    "sched_saved": "Saved. Next backup: {next}",
    # server answers
    "toast_saved": "World saved", "toast_message_sent": "Message sent to everyone", "toast_kicked": "{name} was kicked",
    "toast_banned": "{name} was banned", "toast_unbanned": "{name} can join again", "toast_role": "{name} is now {role}",
    "toast_undone": "{n} change(s) undone", "toast_file_saved": "File saved", "toast_mod_added": "{title} added. Apply to install it.",
    "toast_mod_removed": "Mod removed. Apply to finish.", "toast_mods_updates": "{n} mod(s) have updates. Restart to download them.",
    "toast_mods_uptodate": "All mods are up to date", "toast_backup_deleted": "Backup deleted",
    "err_busy": "Another task is running. Wait until it finishes.", "err_bad_user": "Invalid player name.",
    "err_bad_value": "Invalid value.", "bad_value": "Invalid value.", "must_be_number": "It must be a number.", "unknown_option": "Unknown option.",
    "err_rcon": "The server did not answer: {error}", "err_no_file": "The file does not exist yet.",
    "err_role_cmd": "The server did not accept the role command: {out}",
    "err_confirm": "Type the confirmation word to restore.", "err_no_docker_restore": "To restore, the portal needs Docker access (the docker guard).",
    "err_times": "Write the times like this: 04:00, 16:00", "bad_backup_name": "Invalid backup name.", "backup_not_found": "That backup does not exist.",
    "mod_bad_link": "That does not look like a Workshop link or number.", "mod_steam_unreachable": "Cannot reach Steam. Is there internet?",
    "mod_not_found": "Steam does not know that Workshop item.", "mod_not_pz": "That Workshop item is not a Project Zomboid mod.",
    "mod_already": "That mod is already installed.",
    # jobs
    "job_done": "Done.", "job_error": "Error: {error}",
    "job_name_stop": "Stop the server", "job_name_start": "Start the server", "job_name_restart": "Restart the server",
    "job_name_backup": "Manual backup", "job_name_auto_backup": "Automatic backup", "job_name_restore": "Restore a backup",
    "job_name_mods": "Apply mods",
    "job_already_stopped": "The server was already stopped.", "job_already_running": "The server was already running.",
    "job_saving": "Saving the world…", "job_saved": "World saved.", "job_save_failed": "Could not save over RCON ({error}). Stopping anyway: the server saves when it gets the signal.",
    "job_stopping": "Stopping the container (up to 2 minutes)…", "job_stopped": "Server stopped safely.",
    "job_starting": "Starting the container…", "job_started": "Server starting. It accepts players in 1–5 minutes.",
    "job_restarted": "Server restarted. It accepts players in 1–5 minutes.", "job_restart_rcon": "No Docker access: restarting through RCON.",
    "job_copy_as_is": "The server is off or not answering: copying what is on disk.", "job_compressing": "Compressing files…",
    "job_files": "{n} files…", "job_backup_ready": "Backup ready: {name} ({n} files, {size}).", "job_pruned": "Deleted by the keep limit: {name}",
    "job_backup_created": "Backup created.", "job_checking": "Checking {name}…", "job_safety_backup": "Making a safety backup of the current state…",
    "job_nothing_current": "There was no world to back up; continuing.", "job_extracting": "Extracting the backup…",
    "job_restored_files": "Files restored.", "job_left_stopped": "The server was off before; leaving it off.",
    "job_restored": "Backup restored.", "job_writing_mods": "Writing the mod list to the server settings…",
    "job_mods_applied": "Mods applied. The server is downloading them; the first start with new mods takes longer.",
    "job_mods_warning_self_managed": "Warning: SELF_MANAGED_MODS is not true on the game container; it may erase the mod list.",
    # activity
    "act_join": "{name} joined", "act_leave": "{name} left · played {dur}", "act_stopped": "Server stopped",
    "act_started": "Server started", "act_restarted": "Server restarted", "act_backup": "{kind} backup made · {size}",
    "act_restored": "Backup restored: {name}", "act_option": "{option} changed to {value}", "act_raw": "{file} edited by hand",
    "act_mod_added": "Mod added: {title}", "act_mods_applied": "Mods applied ({n} active)", "act_saved": "World saved",
    "act_message": "Message to everyone: “{text}”", "act_kick": "{name} was kicked", "act_ban": "{name} was banned",
    "act_unban": "{name} was unbanned", "act_role": "{name} is now {role}",
    "act_cores": "CPU cores limited to {n}", "act_cores_all": "CPU cores: all", "act_ram": "Server RAM set to {n} GB (applies on restart)",
    # resources
    "res_usage": "Resource usage", "res_cpu": "CPU use", "res_ram": "RAM use", "res_live": "live · every 5 s",
    "res_cores_some": "{n} of {total} cores assigned · use of the whole machine",
    "res_cores_all": "All cores ({total}) available · use of the whole machine",
    "res_host": "Machine: {total} GB in total · {free} GB free", "res_ram_of": "of the {gb} GB reserved for the game",
    "res_no_data": "No data: the docker guard did not answer.", "res_title": "Server resources",
    "res_ram_title": "RAM for the server", "res_ram_help": "The most RAM the game may use. Recommended 4–8 GB; add 1 GB for every 5 players or if you use many mods. It starts with 1 GB and grows as needed.",
    "res_ram_range": "from {lo} to {hi} GB", "res_ram_warn": "This leaves less than 4 GB for the system and your other apps.",
    "res_ram_less": "Less RAM", "res_ram_more": "More RAM",
    "res_cores_title": "CPU cores", "res_cores_help": "Limiting cores leaves power free for the other apps on this machine.",
    "res_all": "All", "res_note": "Cores change at once. RAM applies when the server restarts.",
    "res_pending": "RAM: {n} GB on next restart", "btn_discard": "Discard", "btn_save_changes": "Save changes",
    "ask_res_restart": "Restart now to use {n} GB?",
    "ask_res_restart_text": "The new RAM applies on restart. The world is saved and everyone is disconnected for 1–3 minutes. If you prefer, cancel and it applies on the next restart.",
    "btn_restart_now": "Restart now", "toast_res_cores": "CPU cores changed", "toast_res_saved": "Changes saved",
    "err_res_ram": "RAM must be between {lo} and {hi} GB.", "err_res_cores": "Cores must be between 0 (all) and {n}.",
    "err_docker": "Docker did not accept it: {error}",
    # time words
    "today": "Today", "yesterday": "Yesterday", "ago_min": "{n} min ago", "ago_h": "{n} h ago", "ago_d": "{n} days ago", "just_now": "just now",
    # dashboard: server buttons, game version, portal updates
    "ctl_server": "Server controls", "res_ram_used": "RAM in use", "res_limit_of": "of the",
    "ver_title": "Versions", "ver_game": "Game version", "ver_portal": "Portal version", "ver_pending": "Changes on restart",
    "ver_auto_on": "updates at every start", "ver_auto_off": "does not update at start",
    "branch_stable": "Stable version", "branch_b41": "Build 41 ({name})", "branch_other": "Branch “{name}”",
    "upd_new": "New: {v}", "upd_available_sub": "Version {v} is ready.", "upd_checking": "Checking for updates…",
    "upd_uptodate": "You have the latest version.", "upd_check_failed": "Could not check for updates (no internet?).",
    "upd_manual": "To update, run this where docker-compose.yml is:", "btn_update_now": "Update now",
    "upd_working": "Updating… the portal restarts and this page reloads by itself (about a minute).",
    "upd_still_old": "It is taking long. Wait a bit and reload; if nothing changes, see Troubleshooting.",
    "ask_update_portal": "Update the portal?", "ask_update_portal_text": "The portal restarts for about a minute. The game server keeps running and nobody is disconnected.",
    "game_title": "Game version", "game_pending": "{name}: applies when the server restarts",
    "game_branch_title": "Which version of the game", "game_branch_help": "Stable is the normal version everyone plays. Pick another only if you know you need it.",
    "game_stable": "Stable", "game_b41": "Build 41 (old)", "game_other": "Another branch…",
    "game_other_label": "Steam branch name (for example the test version)",
    "game_warn_41": "Careful: worlds from Build 41 do not work in Build 42, and the other way round. A backup is made first, but the world will not load.",
    "game_auto_title": "Updates", "game_auto_help": "When it is on, every time the server starts it downloads the newest game version of the branch chosen above.",
    "game_auto_label": "Update the game every time the server starts",
    "game_note": "The change applies when you restart the server, which downloads the game (it can take several minutes).",
    "ask_game_branch": "Switch the game to “{name}”?", "ask_game_branch_text": "A backup is made first. On the next restart the server downloads that version.",
    "ask_game_41_text": "Build 41 and Build 42 worlds are NOT compatible. A backup is made first, but after the restart the current world will not load. Continue only if you know what you are doing.",
    "err_no_updater": "The updater is not installed. To update, run the two commands shown on the Dashboard.",
    "err_updater_down": "The updater does not answer. Check that the zomboid-updater container is running.",
    "err_game_branch": "That branch name is not valid (letters, numbers, . _ - up to 40).",
    "toast_updating": "Updating the portal…", "toast_game_saved": "Game settings saved",
    "job_name_branch": "Change the game version", "job_backup_skipped": "No backup made ({error}). Going on.",
    "job_branch_saved": "Version “{name}” saved. Restart the server to apply it.", "job_branch_done": "Saved. Restart the server to download that version.",
    "act_portal_update": "Portal update requested", "act_game_auto_on": "Game updates at every start: on", "act_game_auto_off": "Game updates at every start: off",
    "act_game_branch": "Game version set to “{name}” (applies on restart)",
    # problems page
    "nav_versions": "Versions", "ver_sub": "Everything that changed in each version of the portal", "ver_installed": "Installed", "ver_new": "Available", "ver_new_note": "Not installed yet. Press Update now on the Dashboard to get it.",
    "nav_restarts": "Restarts", "restart_sub": "Restart the server by itself at the times you choose, warning the players first",
    "restart_card": "Automatic restarts", "restart_at": "At these times", "restart_at_hint": "24-hour time, separated by spaces or commas. Example: 04:00 16:00",
    "restart_days": "On these days", "restart_announce": "Warn the players", "restart_announce_hint": "In the game chat: 30, 20, 15, 10, 5, 2 and 1 minute before, then 30 and 10 seconds before.",
    "restart_backup": "Make a backup first", "restart_backup_hint": "Adds a backup before restarting (the restart already saves the world).",
    "restart_next": "Next restart", "restart_sched_off": "Automatic restarts are off", "restart_saved": "Saved. Next restart: {next}",
    "restart_last": "Last automatic restart", "restart_none": "None yet",
    "restart_notes": "It is skipped if the server is stopped, or if the portal was off or busy (backup, update, restore) at that time. If players are connected, they get the warnings and the restart happens anyway.",
    "day_0": "Mon", "day_1": "Tue", "day_2": "Wed", "day_3": "Thu", "day_4": "Fri", "day_5": "Sat", "day_6": "Sun",
    "err_days": "Choose at least one day.", "job_name_auto_restart": "Automatic restart", "act_auto_restart": "Automatic restart done",
    "act_auto_restart_failed": "Automatic restart failed: {error}", "dash_next_restart": "Next automatic restart: {when}",
    "nav_problems": "Problems", "prob_sub": "What is going wrong on the server, and which mod is probably behind it",
    "prob_state_ok": "No problems found", "prob_state_warn": "Warnings found", "prob_state_bad": "Problems found",
    "prob_scope_last_start": "Looking at the log since the last start of the server.",
    "prob_scope_recent": "Looking at the most recent part of the log.", "prob_scope_none": "There is no server log yet.",
    "prob_ok_text": "The log shows nothing to worry about. The normal Build 42 messages are ignored on purpose.",
    "prob_k_file_missing": "A mod asks for files that are missing", "prob_k_bad_xml": "A mod has a broken data file",
    "prob_k_script": "A script (Lua) error", "prob_k_memory": "The game ran out of memory", "prob_k_java": "Java crashed",
    "prob_k_mod_missing": "A mod is missing or was not found", "prob_k_other": "Another error",
    "prob_k_soft_reset": "Soft Reset is turned on (SOFTRESET)",
    "prob_h_soft_reset": "The game image says Soft Reset does not work yet and can crash the server. Remove SOFTRESET from the game's settings in docker-compose.yml and restart.",
    "prob_k_bad_name": "The server name \"{name}\" has spaces or special characters",
    "prob_h_bad_name": "The image warns that spaces or special characters in SERVERNAME make the admin account fail. Use only letters, numbers, - and _ in docker-compose.yml, then restart.",
    "prob_k_ini_mismatch": "The mod list in the portal and the server settings do not match",
    "prob_h_ini_mismatch": "The server's .ini lists different mods than the Mods page. Press Apply & restart on the Mods page so both agree.",
    "prob_k_b41": "{title} is only for Build 41 and this server runs Build 42",
    "prob_k_c_oom": "Docker stopped the game because it used too much memory",
    "prob_k_c_restarts": "The game server restarted by itself {n} time(s) (last error code {code})",
    "prob_k_c_exit": "The game server stopped with error code {code}",
    "prob_h_file_missing": "Usually the server keeps running and only that mod's animations or items are affected. It often happens when a mod made on Windows is used on a Linux server (file names differ in upper and lower case). If you do not need the mod, turn it off; if you do, tell its author.",
    "prob_h_bad_xml": "A file of the mod cannot be read. The rest of the game usually keeps working. Turn the mod off, or look for a newer version.",
    "prob_h_script": "A mod script stopped halfway. It usually affects only that mod. If it started after you added a mod, turn it off and restart.",
    "prob_h_memory": "Give the game more RAM in the Dashboard, or remove the heaviest mods.",
    "prob_h_java": "The game's Java program crashed. Check the RAM in the Dashboard and the last lines of the log in Console & logs.",
    "prob_h_mod_missing": "The list asks for a mod that is not installed or was not downloaded. Check the mod in Mods and restart the server so Steam downloads it.",
    "prob_h_other": "The log has this error. If something does not work for players, send this report.",
    "prob_h_b41": "Mods made for Build 41 usually do not work on Build 42. Turn it off, or look for its Build 42 version.",
    "prob_h_c_oom": "Raise the game's RAM limit in the Dashboard (and make sure the computer has that much free).",
    "prob_h_c_restarts": "Docker restarts the game when it crashes. Look at the last lines of the log before the restart in Console & logs.",
    "prob_h_c_exit": "Look at the last lines of the log in Console & logs to see what happened before it stopped.",
    "prob_mod_probable": "Probably caused by: {title}", "prob_mod_unlisted": "Mod folder “{title}” (not in your list)",
    "prob_mod_off": "Already turned off", "prob_no_mod": "Could not tell which mod. It may come from the game itself.",
    "prob_times": "×{n}", "prob_examples": "Examples", "btn_disable_mod": "Turn this mod off",
    "btn_rescan": "Scan again", "btn_copy_report": "Copy report", "toast_report_copied": "Report copied",
    "toast_mod_disabled": "{title} is turned off. Go to Mods and press Apply and restart.",
    "prob_banner": "The server log shows {n} thing(s) to look at.", "prob_see": "See problems",
    "prob_container": "Game server", "prob_mods": "Mods", "prob_logs": "Server log",
}

ES = {
    "nav_label": "Menú principal", "brand_sub": "Panel de control del servidor", "language": "Idioma", "logout": "Cerrar sesión",
    "nav_dashboard": "Panel", "nav_players": "Jugadores", "nav_mods": "Mods", "nav_server": "Servidor",
    "nav_world": "Mundo", "nav_console": "Consola y logs", "nav_backups": "Backups",
    "nav_files": "Archivos", "files_sub": "Abre, edita, sube y descarga los archivos del servidor y los backups",
    "btn_new_folder": "Nueva carpeta", "btn_upload": "Subir archivos", "btn_rename": "Cambiar nombre", "btn_save": "Guardar",
    "col_name": "Nombre", "col_modified": "Modificado", "files_path": "Ruta", "files_where": "Dónde",
    "files_root_server": "Servidor", "files_root_backups": "Backups", "files_up": "Carpeta anterior",
    "files_items": "{n} elementos", "files_item": "1 elemento", "files_empty": "Esta carpeta está vacía.",
    "files_dirs": "{n} carpetas", "files_dirs_1": "1 carpeta", "files_files": "{n} archivos", "files_files_1": "1 archivo", "files_max_upload": "subidas de hasta {size}",
    "files_running_warn": "El servidor está encendido. Puede volver a escribir sus archivos al guardar el mundo o al apagarse. Para cambiar opciones usa Servidor o Mundo; para mover o borrar partes del mundo, deténlo primero.",
    "files_editor": "Editor", "files_content": "Contenido del archivo", "files_unsaved": "Sin guardar",
    "files_bak_note": "Antes de guardar se hace una copia .bak del archivo. Los cambios se aplican al reiniciar el servidor.",
    "files_binary": "Este archivo no es de texto ({size}). No se puede ver aquí, pero puedes descargarlo.",
    "files_too_big": "Este archivo es muy grande para editarlo aquí ({size}). Descárgalo.",
    "files_scope": "Solo ves la carpeta del servidor y la de backups. El resto de este equipo no es accesible desde el portal.",
    "ask_new_folder": "Nueva carpeta", "ask_new_folder_text": "Se crea dentro de la carpeta que estás viendo.", "ask_new_folder_ph": "Nombre de la carpeta",
    "btn_create": "Crear", "ask_rename": "Cambiar nombre", "ask_rename_text": "Nombre nuevo para “{name}”.",
    "ask_delete_file": "¿Borrar {name}?", "ask_delete_file_text": "Se borra el archivo. No se puede deshacer.",
    "ask_delete_dir_text": "Se borra la carpeta y todo lo que tiene adentro. No se puede deshacer.",
    "ask_leave_unsaved": "Tienes cambios sin guardar.", "uploading": "Subiendo {n} archivo(s)…",
    "toast_file_saved_bak": "Guardado (copia en {bak})", "toast_folder_created": "Carpeta {name} creada", "toast_renamed": "Ahora se llama {name}",
    "toast_deleted": "{name} borrado", "toast_uploaded": "{n} archivo(s) subido(s)",
    "err_files_root": "Lugar desconocido.", "err_files_path": "Esa ruta no está permitida.", "err_files_missing": "Ese archivo o carpeta no existe.",
    "err_files_not_dir": "Eso no es una carpeta.", "err_files_not_file": "Eso no es un archivo.", "err_files_name": "Nombre no válido.",
    "err_files_exists": "Ya hay algo llamado {name} aquí. Cámbiale el nombre o bórralo primero.",
    "err_files_root_change": "La carpeta principal no se puede renombrar ni borrar.", "err_files_too_big": "El texto es muy grande para guardarlo aquí.",
    "err_files_none": "Elige al menos un archivo.", "err_files_os": "El sistema de archivos no lo permitió: {error}",
    "act_file_saved": "Archivo editado: {file}", "act_folder_created": "Carpeta creada: {file}", "act_file_renamed": "{file} ahora se llama {name}",
    "act_file_deleted": "Borrado: {file}", "act_files_uploaded": "{n} archivo(s) subido(s) a {file}",
    "close": "Cerrar", "cancel": "Cancelar", "confirm": "Confirmar", "all": "Todas", "now": "Ahora", "loading": "Cargando…",
    "summary": "Resumen", "filter": "Filtro", "server": "Servidor", "remove": "Quitar", "saved": "Guardado",
    "state_online": "En línea", "state_starting": "Arrancando…", "state_stopped": "Detenido", "state_unknown": "Sin respuesta",
    "up_since": "Encendido hace {time}", "stopped_hint": "El servidor está detenido. Arráncalo desde Backups → Control del servidor.",
    "starting_hint": "El servidor está arrancando o todavía no responde. El primer arranque puede tardar 5–10 minutos.",
    "btn_save_world": "Guardar mundo", "btn_restart": "Reiniciar", "btn_message_all": "Mensaje a todos",
    "stat_online": "Jugadores en línea", "stat_known": "{n} han jugado en este servidor", "stat_uptime": "Tiempo encendido",
    "stat_next_backup": "Próximo backup", "stat_last_backup": "Último backup", "no_backups_yet": "Todavía no hay backups.",
    "sched_off": "Backups automáticos apagados", "sched_at": "A las {times}", "sched_every": "Cada {n} horas",
    "online_players": "Jugadores en línea", "see_all": "Ver todos", "col_player": "Jugador", "col_joined": "Conectado",
    "col_session": "Esta sesión", "col_total": "Tiempo total", "col_actions": "Acciones",
    "nobody_online": "Nadie conectado ahora mismo.", "server_not_answering": "El servidor no responde ahora mismo.",
    "recent_activity": "Actividad reciente", "no_activity": "Nada todavía. Aquí aparecerán conexiones, backups y cambios.",
    "services": "Servicios", "svc_container_on": "Contenedor encendido", "svc_container_off": "Contenedor detenido",
    "svc_container_unknown": "Sin acceso a Docker", "svc_rcon_ok": "RCON conectado", "svc_rcon_no": "RCON no responde",
    "svc_sched_on": "Backups automáticos activos", "svc_sched_off": "Backups automáticos apagados",
    "svc_pending": "{n} cambio(s) esperando un reinicio",
    "default_passwords": "Seguridad: {names} sigue con el valor de ejemplo del docker-compose.yml. Cualquiera podría entrar al juego como admin. Cámbialo en docker-compose.yml y ejecuta: docker compose up -d",
    "btn_kick": "Expulsar", "btn_ban": "Banear", "btn_unban": "Desbanear",
    "role_admin": "Admin", "role_moderator": "Moderador", "role_player": "Jugador", "role": "Rol",
    "players_sub": "{on} en línea · {all} han jugado · {banned} baneados", "search_player": "Buscar jugador",
    "tab_online": "En línea", "tab_all": "Todos", "tab_staff": "Admins y mods", "tab_banned": "Baneados",
    "players_list": "Lista de jugadores", "col_status": "Estado", "col_sessions": "Sesiones", "col_last": "Última vez",
    "status_online": "En línea", "status_offline": "Desconectado", "status_banned": "Baneado", "see_player": "Ver a {name}",
    "no_players_match": "No hay jugadores que coincidan.", "player_detail": "Detalle del jugador", "pick_player": "Elige un jugador para ver su ficha.",
    "first_seen": "Primera vez", "avg_session": "Promedio por sesión", "last_sessions": "Últimas sesiones",
    "no_sessions": "Todavía no hay sesiones registradas.",
    "players_note": "El tiempo de juego lo cuenta el portal desde que se instaló, revisando cada 30 segundos.",
    "mods_sub": "{n} mods instalados · {on} activos · los mods se descargan al reiniciar el servidor",
    "btn_check_updates": "Buscar actualizaciones", "btn_apply_restart": "Aplicar y reiniciar",
    "mods_need_self_managed": "SELF_MANAGED_MODS no está en \"true\" en el contenedor del juego, así que borrará la lista de mods en cada arranque. Usa el docker-compose.yml del proyecto.",
    "mods_pending": "Hay cambios de mods sin aplicar. Se aplican al reiniciar el servidor.",
    "add_mod": "Agregar un mod", "mod_link": "Enlace o número del Workshop", "mod_link_ph": "Pega el enlace del Steam Workshop o su número",
    "btn_search": "Buscar", "mod_searching": "Buscando en el Steam Workshop…", "mod_ids_found": "Mod IDs encontrados en la página del Workshop",
    "mod_no_ids": "La página del Workshop no dice su Mod ID. Búscalo en la descripción del mod y escríbelo aquí.",
    "mod_manual_ids": "Mod ID(s), separados por ;", "btn_add_to_server": "Agregar al servidor",
    "how_it_works": "Cómo funciona", "mods_step1": "Pega el enlace de un mod del Steam Workshop y dale a Buscar.",
    "mods_step2": "El portal lee su nombre y sus Mod IDs, y te avisa si no está hecho para la 42.",
    "mods_step3": "Dale a Aplicar y reiniciar: el servidor descarga los mods. Un mod nuevo puede necesitar un segundo reinicio.", "mods_step4": "Los jugadores los descargan solos al entrar.",
    "mods_backup_note": "Antes de aplicar se hace un backup automático, por si un mod da problemas.",
    "installed_mods": "Mods instalados", "mods_order_hint": "Usa las flechas para cambiar el orden de carga", "server_build": "servidor build {b}",
    "mods_b41_warning": "Hay mods hechos solo para la 41. Activarlos puede impedir que el servidor arranque.",
    "col_order": "Orden", "col_mod": "Mod", "col_mod_id": "Mod ID", "col_version": "Versión", "col_active": "Activo",
    "move_up": "Subir", "move_down": "Bajar", "tag_new": "NUEVO", "map": "Mapa", "only_b41": "Solo B41",
    "no_mods": "No hay mods instalados. Agrega uno arriba.", "compat_b42": "Build 42", "compat_unknown": "Build desconocido",
    "has_map": "Mapa: {name}", "no_map": "Sin mapa", "already_installed": "Ya está instalado",
    "server_sub": "Opciones de {file} · cada cambio se guarda al momento", "world_sub": "Reglas del mundo de {file} · algunas solo afectan zonas que nadie ha explorado",
    "search_option": "Buscar opción", "search_option_ph_server": "Buscar opción… (pvp, chat, refugio)",
    "search_option_ph_world": "Buscar regla… (zombis, loot, luz)",
    "no_file_yet": "{file} todavía no existe. El servidor lo crea la primera vez que arranca: vuelve en unos minutos.",
    "pending_changes": "{n} cambio(s) guardado(s) · se aplican al reiniciar el servidor.", "btn_undo": "Deshacer", "btn_restart_now": "Reiniciar ahora",
    "changed": "CAMBIADO", "protected": "Protegida", "no_options_match": "Ninguna opción coincide.",
    "edit_whole_file": "Editar el archivo completo", "edit_whole_file_hint": "Avanzado. Antes de guardar se deja una copia (.bak) del archivo.",
    "btn_save_file": "Guardar archivo",
    "group_access": "Acceso", "group_gameplay": "Jugabilidad", "group_chat": "Chat y voz", "group_safehouse": "Refugios y facciones",
    "group_advanced": "Avanzado", "group_zombies": "Zombis", "group_resources": "Recursos y progreso", "group_time": "Tiempo",
    "group_character": "Personaje y mapa", "group_vehicles": "Vehículos", "group_other": "Otras",
    "lock_rcon": "La usa el portal para hablar con el servidor. Se pone en docker-compose.yml.",
    "lock_compose": "Lo pone docker-compose.yml.", "lock_mods": "Se maneja desde la página de Mods.",
    "console_sub": "Manda comandos al servidor y mira lo que pasa en vivo", "btn_download_log": "Descargar log",
    "console": "Consola", "command": "Comando", "command_ph": "Escribe un comando… (help los muestra todos)", "btn_run": "Ejecutar",
    "quick": "Rápidos", "quick_msg": "Reinicio en 10 minutos", "console_empty": "Aquí aparecen las respuestas de los comandos.",
    "server_logs": "Log del servidor", "f_conn": "Conexiones", "f_warn": "Avisos", "f_err": "Errores", "hide_spam": "Ocultar ruido",
    "live": "En vivo", "lv_conn": "CONEXIÓN", "lv_warn": "AVISO", "lv_err": "ERROR", "no_log_lines": "Nada que mostrar con este filtro.",
    "log_foot": "Mostrando {n} líneas · {spam} líneas de ruido ocultas", "log_foot1": "Mostrando 1 línea · {spam} líneas de ruido ocultas",
    "ctr_on": "Encendido", "ctr_off": "Detenido", "ctr_unknown": "Desconocido", "live_on": "se actualiza solo", "live_off": "en pausa",
    "backups_sub": "Copias del mundo, la configuración y las cuentas de jugadores", "btn_backup_now": "Crear backup ahora",
    "stat_saved_backups": "Backups guardados", "in_total": "{size} en total", "stat_free_space": "Espacio libre", "pct_free": "{n}% del disco libre",
    "ready_to_restore": "Listo para restaurar", "no_docker": "Sin acceso a Docker",
    "auto_backups": "Backups automáticos", "frequency": "Frecuencia", "frequency_hint": "Cada cierto tiempo o a horas fijas.",
    "every_n_hours": "Cada N horas", "fixed_times": "Horas fijas", "every": "Cada", "every_hint": "Horas entre un backup y el siguiente.",
    "hours": "horas", "at_times": "A estas horas", "at_times_hint": "Hora del servidor, separadas por comas.",
    "keep_auto": "Guardar automáticos", "keep_hint": "Los más viejos se borran solos. 0 = sin límite.",
    "keep_manual": "Guardar manuales", "keep_safety": "Guardar de seguridad", "keep_zero": "0 = sin límite.",
    "announce": "Avisar en el juego", "announce_hint": "Un mensaje en el chat antes de cada backup automático.",
    "server_control": "Control del servidor",
    "server_control_hint": "Detener guarda el mundo antes de apagar. Restaurar un backup detiene y vuelve a encender el servidor solo.",
    "btn_stop": "Detener", "btn_start": "Arrancar",
    "no_docker_hint": "El portal no llega al portero de Docker, así que no puede detener ni arrancar el servidor.",
    "saved_backups": "Backups guardados", "kind_auto_pl": "Automáticos", "kind_manual_pl": "Manuales", "kind_safety_pl": "De seguridad",
    "kind_auto": "Automático", "kind_manual": "Manual", "kind_safety": "De seguridad",
    "col_date": "Fecha", "col_type": "Tipo", "col_note": "Nota", "col_size": "Tamaño", "btn_download": "Descargar",
    "btn_restore": "Restaurar", "btn_delete": "Borrar", "other_server": "de otro servidor: {name}",
    "no_backups_kind": "No hay backups de este tipo.",
    "login_title": "Entrar", "password": "Contraseña", "btn_login": "Entrar",
    "login_hint": "Úsalo solo dentro de tu red de casa (o con una VPN como Tailscale).",
    "login_wrong": "Contraseña incorrecta.", "login_left": "Te quedan {n} intentos.", "login_locked": "Demasiados intentos fallidos. Espera {n} minutos.",
    "setup_title": "Crea la contraseña del portal",
    "setup_hint": "¡Bienvenido! Es la primera vez que se abre el portal. Elige la contraseña con la que vas a entrar (10 caracteres o más).",
    "new_password": "Contraseña nueva", "repeat_password": "Repite la contraseña", "btn_create_password": "Crear contraseña y entrar",
    "setup_short": "Usa al menos {n} caracteres.", "setup_mismatch": "Las dos contraseñas no son iguales.",
    "err_network": "No se llega al portal. ¿Está encendido?", "err_generic": "Algo salió mal.",
    "type_to_confirm": "Escribe {word} para confirmar", "job_running": "En curso…", "job_finished": "Terminado", "job_failed": "Falló",
    "ask_restart": "¿Reiniciar el servidor?", "ask_restart_text": "Se guarda el mundo y se desconecta a todos. Vuelve a estar en línea en 1–5 minutos.",
    "ask_stop": "¿Detener el servidor?", "ask_stop_text": "Se guarda el mundo y se desconecta a todos. Se queda apagado hasta que le des a Arrancar.",
    "ask_kick": "¿Expulsar a {name}?", "ask_kick_text": "Se desconecta. Puede volver a entrar.",
    "ask_ban": "¿Banear a {name}?", "ask_ban_text": "Se desconecta y no podrá volver a entrar hasta que lo desbanees en Jugadores.",
    "ask_message_text": "Les aparece en el chat a todos los jugadores conectados.", "ask_message_ph": "Ej: Reinicio en 10 minutos", "btn_send": "Enviar",
    "err_empty_message": "Escribe un mensaje primero.", "err_empty_command": "Escribe un comando.",
    "ask_save_file": "¿Guardar el archivo completo?", "ask_save_file_text": "Se guarda una copia del archivo actual como .bak. Los cambios se aplican al reiniciar el servidor.",
    "mod_paste_first": "Pega primero un enlace del Workshop.", "mod_pick_id": "Elige al menos un Mod ID.",
    "ask_b41_mod": "Este mod es para la 41", "ask_b41_mod_text": "En un servidor de la 42 puede impedir que arranque o expulsar a los jugadores al entrar.",
    "btn_add_anyway": "Agregar igual", "btn_enable_anyway": "Activar igual",
    "ask_remove_mod": "¿Quitar {title}?", "ask_remove_mod_text": "Se quita del servidor al aplicar. Los objetos de este mod pueden desaparecer del mundo.",
    "checking_updates": "Revisando el Workshop…",
    "ask_apply_mods": "¿Aplicar los mods y reiniciar?", "ask_apply_mods_text": "1. Se hace un backup del mundo.\n2. Se escribe la lista de mods en la configuración del servidor.\n3. El servidor se reinicia y descarga los mods. Un mod nuevo a veces termina de instalarse en el segundo arranque; si falta alguno, reinicia otra vez.",
    "ask_backup_text": "Se guarda el mundo y se copia en un .zip. No hace falta apagar el servidor.",
    "ask_backup_ph": "Nota opcional (ej: antes de poner mods)", "btn_create_backup": "Crear backup",
    "restore_word": "RESTAURAR", "ask_restore": "¿Restaurar el backup del {when}?",
    "ask_restore_text": "1. Se guarda el mundo y se apaga el servidor.\n2. Se hace un backup de seguridad del estado actual.\n3. Se reemplaza el mundo, la configuración y las cuentas.\n4. Se vuelve a encender el servidor.\n\nLo jugado después de ese backup se pierde (queda en el backup de seguridad).",
    "ask_delete_backup": "¿Borrar este backup?", "ask_delete_backup_text": "Backup del {when}. Se borra para siempre.",
    "sched_saved": "Guardado. Próximo backup: {next}",
    "toast_saved": "Mundo guardado", "toast_message_sent": "Mensaje enviado a todos", "toast_kicked": "{name} fue expulsado",
    "toast_banned": "{name} fue baneado", "toast_unbanned": "{name} ya puede volver a entrar", "toast_role": "{name} ahora es {role}",
    "toast_undone": "{n} cambio(s) deshecho(s)", "toast_file_saved": "Archivo guardado", "toast_mod_added": "{title} agregado. Aplica para instalarlo.",
    "toast_mod_removed": "Mod quitado. Aplica para terminar.", "toast_mods_updates": "{n} mod(s) tienen actualización. Reinicia para descargarla.",
    "toast_mods_uptodate": "Todos los mods están al día", "toast_backup_deleted": "Backup borrado",
    "err_busy": "Hay otra tarea en curso. Espera a que termine.", "err_bad_user": "Nombre de jugador no válido.",
    "err_bad_value": "Valor no válido.", "bad_value": "Valor no válido.", "must_be_number": "Tiene que ser un número.", "unknown_option": "Opción desconocida.",
    "err_rcon": "El servidor no respondió: {error}", "err_no_file": "El archivo todavía no existe.",
    "err_role_cmd": "El servidor no aceptó el comando de rol: {out}",
    "err_confirm": "Escribe la palabra de confirmación para restaurar.", "err_no_docker_restore": "Para restaurar, el portal necesita acceso a Docker (el portero).",
    "err_times": "Escribe las horas así: 04:00, 16:00", "bad_backup_name": "Nombre de backup no válido.", "backup_not_found": "Ese backup no existe.",
    "mod_bad_link": "Eso no parece un enlace ni un número del Workshop.", "mod_steam_unreachable": "No se llega a Steam. ¿Hay internet?",
    "mod_not_found": "Steam no conoce ese elemento del Workshop.", "mod_not_pz": "Ese elemento del Workshop no es un mod de Project Zomboid.",
    "mod_already": "Ese mod ya está instalado.",
    "job_done": "Listo.", "job_error": "Error: {error}",
    "job_name_stop": "Detener el servidor", "job_name_start": "Arrancar el servidor", "job_name_restart": "Reiniciar el servidor",
    "job_name_backup": "Backup manual", "job_name_auto_backup": "Backup automático", "job_name_restore": "Restaurar un backup",
    "job_name_mods": "Aplicar mods",
    "job_already_stopped": "El servidor ya estaba detenido.", "job_already_running": "El servidor ya estaba encendido.",
    "job_saving": "Guardando el mundo…", "job_saved": "Mundo guardado.", "job_save_failed": "No se pudo guardar por RCON ({error}). Se detiene igual: el servidor guarda al recibir la señal.",
    "job_stopping": "Deteniendo el contenedor (hasta 2 minutos)…", "job_stopped": "Servidor detenido de forma segura.",
    "job_starting": "Arrancando el contenedor…", "job_started": "Servidor arrancando. Acepta jugadores en 1–5 minutos.",
    "job_restarted": "Servidor reiniciado. Acepta jugadores en 1–5 minutos.", "job_restart_rcon": "Sin acceso a Docker: se reinicia por RCON.",
    "job_copy_as_is": "El servidor está apagado o no responde: se copia lo que hay en disco.", "job_compressing": "Comprimiendo archivos…",
    "job_files": "{n} archivos…", "job_backup_ready": "Backup listo: {name} ({n} archivos, {size}).", "job_pruned": "Borrado por el límite de copias: {name}",
    "job_backup_created": "Backup creado.", "job_checking": "Revisando {name}…", "job_safety_backup": "Haciendo un backup de seguridad del estado actual…",
    "job_nothing_current": "No había mundo que respaldar; se sigue.", "job_extracting": "Extrayendo el backup…",
    "job_restored_files": "Archivos restaurados.", "job_left_stopped": "El servidor estaba apagado antes; se deja apagado.",
    "job_restored": "Backup restaurado.", "job_writing_mods": "Escribiendo la lista de mods en la configuración…",
    "job_mods_applied": "Mods aplicados. El servidor los está descargando; el primer arranque con mods nuevos tarda más.",
    "job_mods_warning_self_managed": "Aviso: SELF_MANAGED_MODS no está en true en el contenedor del juego; puede borrar la lista de mods.",
    "act_join": "{name} se conectó", "act_leave": "{name} se desconectó · jugó {dur}", "act_stopped": "Servidor detenido",
    "act_started": "Servidor arrancado", "act_restarted": "Servidor reiniciado", "act_backup": "Backup {kind} · {size}",
    "act_restored": "Backup restaurado: {name}", "act_option": "{option} cambiado a {value}", "act_raw": "{file} editado a mano",
    "act_mod_added": "Mod agregado: {title}", "act_mods_applied": "Mods aplicados ({n} activos)", "act_saved": "Mundo guardado",
    "act_message": "Mensaje a todos: “{text}”", "act_kick": "{name} fue expulsado", "act_ban": "{name} fue baneado",
    "act_unban": "{name} fue desbaneado", "act_role": "{name} ahora es {role}",
    "act_cores": "Núcleos de CPU limitados a {n}", "act_cores_all": "Núcleos de CPU: todos", "act_ram": "RAM del servidor a {n} GB (se aplica al reiniciar)",
    "res_usage": "Uso de recursos", "res_cpu": "Uso de CPU", "res_ram": "Uso de RAM", "res_live": "en vivo · cada 5 s",
    "res_cores_some": "{n} de {total} núcleos asignados · uso de todo el equipo",
    "res_cores_all": "Todos los núcleos ({total}) disponibles · uso de todo el equipo",
    "res_host": "Equipo: {total} GB en total · {free} GB libres", "res_ram_of": "de los {gb} GB reservados para el juego",
    "res_no_data": "Sin datos: el portero de Docker no respondió.", "res_title": "Recursos del servidor",
    "res_ram_title": "RAM para el servidor", "res_ram_help": "Lo máximo de RAM que puede usar el juego. Recomendado 4–8 GB; suma 1 GB por cada 5 jugadores o si usas muchos mods. Empieza con 1 GB y crece según lo necesite.",
    "res_ram_range": "de {lo} a {hi} GB", "res_ram_warn": "Esto deja menos de 4 GB para el sistema y tus otras apps.",
    "res_ram_less": "Menos RAM", "res_ram_more": "Más RAM",
    "res_cores_title": "Núcleos de CPU", "res_cores_help": "Limitar núcleos deja potencia libre para las otras apps del equipo.",
    "res_all": "Todos", "res_note": "Los núcleos cambian al instante. La RAM se aplica al reiniciar el servidor.",
    "res_pending": "RAM: {n} GB al próximo reinicio", "btn_discard": "Descartar", "btn_save_changes": "Guardar cambios",
    "ask_res_restart": "¿Reiniciar ahora para usar {n} GB?",
    "ask_res_restart_text": "La RAM nueva se aplica al reiniciar. Se guarda el mundo y se desconecta a todos por 1–3 minutos. Si prefieres, cancela y se aplica en el próximo reinicio.",
    "btn_restart_now": "Reiniciar ahora", "toast_res_cores": "Núcleos de CPU cambiados", "toast_res_saved": "Cambios guardados",
    "err_res_ram": "La RAM tiene que estar entre {lo} y {hi} GB.", "err_res_cores": "Los núcleos tienen que estar entre 0 (todos) y {n}.",
    "err_docker": "Docker no lo aceptó: {error}",
    "today": "Hoy", "yesterday": "Ayer", "ago_min": "hace {n} min", "ago_h": "hace {n} h", "ago_d": "hace {n} días", "just_now": "ahora mismo",
    # dashboard: server buttons, game version, portal updates
    "ctl_server": "Controles del servidor", "res_ram_used": "RAM en uso", "res_limit_of": "del límite de",
    "ver_title": "Versiones", "ver_game": "Versión del juego", "ver_portal": "Versión del portal", "ver_pending": "Cambia al reiniciar",
    "ver_auto_on": "se actualiza en cada arranque", "ver_auto_off": "no se actualiza al arrancar",
    "branch_stable": "Versión estable", "branch_b41": "Build 41 ({name})", "branch_other": "Rama “{name}”",
    "upd_new": "Nueva: {v}", "upd_available_sub": "La versión {v} está lista.", "upd_checking": "Buscando actualizaciones…",
    "upd_uptodate": "Tienes la última versión.", "upd_check_failed": "No se pudo buscar actualizaciones (¿sin internet?).",
    "upd_manual": "Para actualizar, ejecuta esto donde está docker-compose.yml:", "btn_update_now": "Actualizar ahora",
    "upd_working": "Actualizando… el portal se reinicia y esta página se recarga sola (cerca de un minuto).",
    "upd_still_old": "Está tardando. Espera un poco y recarga; si no cambia, mira Solución de problemas.",
    "ask_update_portal": "¿Actualizar el portal?", "ask_update_portal_text": "El portal se reinicia durante cerca de un minuto. El servidor del juego sigue encendido y nadie se desconecta.",
    "game_title": "Versión del juego", "game_pending": "{name}: se aplica al reiniciar el servidor",
    "game_branch_title": "Qué versión del juego", "game_branch_help": "Estable es la versión normal que juega todo el mundo. Elige otra solo si sabes que la necesitas.",
    "game_stable": "Estable", "game_b41": "Build 41 (antigua)", "game_other": "Otra rama…",
    "game_other_label": "Nombre de la rama de Steam (por ejemplo la versión de pruebas)",
    "game_warn_41": "Cuidado: los mundos de la Build 41 no funcionan en la Build 42, ni al revés. Antes se hace un backup, pero el mundo no cargará.",
    "game_auto_title": "Actualizaciones", "game_auto_help": "Si está activado, cada vez que arranca el servidor descarga la versión más nueva del juego de la rama elegida arriba.",
    "game_auto_label": "Actualizar el juego cada vez que arranca el servidor",
    "game_note": "El cambio se aplica al reiniciar el servidor, que descarga el juego (puede tardar varios minutos).",
    "ask_game_branch": "¿Cambiar el juego a “{name}”?", "ask_game_branch_text": "Primero se hace un backup. En el próximo reinicio el servidor descarga esa versión.",
    "ask_game_41_text": "Los mundos de la Build 41 y la Build 42 NO son compatibles. Se hace un backup antes, pero tras el reinicio el mundo actual no cargará. Sigue solo si sabes lo que haces.",
    "err_no_updater": "El actualizador no está instalado. Para actualizar, ejecuta los dos comandos que salen en el Panel.",
    "err_updater_down": "El actualizador no responde. Revisa que el contenedor zomboid-updater esté encendido.",
    "err_game_branch": "Ese nombre de rama no es válido (letras, números, . _ - hasta 40).",
    "toast_updating": "Actualizando el portal…", "toast_game_saved": "Ajustes del juego guardados",
    "job_name_branch": "Cambiar la versión del juego", "job_backup_skipped": "No se hizo backup ({error}). Sigo.",
    "job_branch_saved": "Versión “{name}” guardada. Reinicia el servidor para aplicarla.", "job_branch_done": "Guardado. Reinicia el servidor para descargar esa versión.",
    "act_portal_update": "Se pidió actualizar el portal", "act_game_auto_on": "Actualizar el juego en cada arranque: sí", "act_game_auto_off": "Actualizar el juego en cada arranque: no",
    "act_game_branch": "Versión del juego a “{name}” (se aplica al reiniciar)",
    # problems page
    "nav_versions": "Versiones", "ver_sub": "Todo lo que cambió en cada versión del portal", "ver_installed": "Instalada", "ver_new": "Disponible", "ver_new_note": "Todavía no instalada. Pulsa Actualizar ahora en el Panel para tenerla.",
    "nav_restarts": "Reinicios", "restart_sub": "Reinicia el servidor solo a las horas que elijas, avisando antes a los jugadores",
    "restart_card": "Reinicios automáticos", "restart_at": "A estas horas", "restart_at_hint": "Hora de 24 horas, separadas por espacios o comas. Ejemplo: 04:00 16:00",
    "restart_days": "En estos días", "restart_announce": "Avisar a los jugadores", "restart_announce_hint": "En el chat del juego: 30, 20, 15, 10, 5, 2 y 1 minuto antes, y luego 30 y 10 segundos antes.",
    "restart_backup": "Hacer un backup antes", "restart_backup_hint": "Agrega un backup antes de reiniciar (el reinicio ya guarda el mundo).",
    "restart_next": "Próximo reinicio", "restart_sched_off": "Los reinicios automáticos están apagados", "restart_saved": "Guardado. Próximo reinicio: {next}",
    "restart_last": "Último reinicio automático", "restart_none": "Ninguno todavía",
    "restart_notes": "Se salta si el servidor está detenido, o si el portal estaba apagado u ocupado (backup, actualización, restauración) a esa hora. Si hay jugadores conectados, reciben los avisos y el reinicio se hace igual.",
    "day_0": "Lun", "day_1": "Mar", "day_2": "Mié", "day_3": "Jue", "day_4": "Vie", "day_5": "Sáb", "day_6": "Dom",
    "err_days": "Elige al menos un día.", "job_name_auto_restart": "Reinicio automático", "act_auto_restart": "Reinicio automático hecho",
    "act_auto_restart_failed": "Falló el reinicio automático: {error}", "dash_next_restart": "Próximo reinicio automático: {when}",
    "nav_problems": "Problemas", "prob_sub": "Qué está fallando en el servidor y qué mod es probablemente el culpable",
    "prob_state_ok": "No se encontraron problemas", "prob_state_warn": "Se encontraron avisos", "prob_state_bad": "Se encontraron problemas",
    "prob_scope_last_start": "Mirando el log desde el último arranque del servidor.",
    "prob_scope_recent": "Mirando la parte más reciente del log.", "prob_scope_none": "Todavía no hay log del servidor.",
    "prob_ok_text": "El log no muestra nada preocupante. Los mensajes normales de la Build 42 se ignoran a propósito.",
    "prob_k_file_missing": "Un mod pide archivos que no existen", "prob_k_bad_xml": "Un mod tiene un archivo de datos dañado",
    "prob_k_script": "Un error de script (Lua)", "prob_k_memory": "El juego se quedó sin memoria", "prob_k_java": "Java se cayó",
    "prob_k_mod_missing": "Falta un mod o no se encontró", "prob_k_other": "Otro error",
    "prob_k_soft_reset": "El Soft Reset está activado (SOFTRESET)",
    "prob_h_soft_reset": "La imagen del juego dice que el Soft Reset todavía no funciona y puede tumbar el servidor. Quita SOFTRESET de la configuración del juego en docker-compose.yml y reinicia.",
    "prob_k_bad_name": "El nombre del servidor \"{name}\" tiene espacios o caracteres especiales",
    "prob_h_bad_name": "La imagen avisa que espacios o caracteres especiales en SERVERNAME hacen fallar la cuenta admin. Usa solo letras, números, - y _ en docker-compose.yml y reinicia.",
    "prob_k_ini_mismatch": "La lista de mods del portal y la configuración del servidor no coinciden",
    "prob_h_ini_mismatch": "El .ini del servidor tiene otros mods distintos a la página Mods. Pulsa Aplicar y reiniciar en Mods para que coincidan.",
    "prob_k_b41": "{title} es solo para Build 41 y este servidor usa Build 42",
    "prob_k_c_oom": "Docker detuvo el juego porque usó demasiada memoria",
    "prob_k_c_restarts": "El servidor del juego se reinició solo {n} vez/veces (último código de error {code})",
    "prob_k_c_exit": "El servidor del juego se detuvo con el código de error {code}",
    "prob_h_file_missing": "Normalmente el servidor sigue funcionando y solo fallan las animaciones u objetos de ese mod. Suele pasar cuando un mod hecho en Windows se usa en un servidor Linux (los nombres de archivo cambian en mayúsculas y minúsculas). Si no necesitas el mod, desactívalo; si lo necesitas, avisa a su autor.",
    "prob_h_bad_xml": "No se puede leer un archivo del mod. El resto del juego normalmente sigue funcionando. Desactiva el mod o busca una versión más nueva.",
    "prob_h_script": "Un script del mod se detuvo a la mitad. Normalmente solo afecta a ese mod. Si empezó después de agregar un mod, desactívalo y reinicia.",
    "prob_h_memory": "Dale más RAM al juego en el Panel o quita los mods más pesados.",
    "prob_h_java": "El programa Java del juego se cayó. Revisa la RAM en el Panel y las últimas líneas del log en Consola y logs.",
    "prob_h_mod_missing": "La lista pide un mod que no está instalado o no se descargó. Revisa el mod en Mods y reinicia el servidor para que Steam lo descargue.",
    "prob_h_other": "El log tiene este error. Si algo no funciona para los jugadores, envía este informe.",
    "prob_h_b41": "Los mods hechos para Build 41 normalmente no funcionan en Build 42. Desactívalo o busca su versión para Build 42.",
    "prob_h_c_oom": "Sube el límite de RAM del juego en el Panel (y asegúrate de que la computadora tenga esa memoria libre).",
    "prob_h_c_restarts": "Docker reinicia el juego cuando se cae. Mira las últimas líneas del log antes del reinicio en Consola y logs.",
    "prob_h_c_exit": "Mira las últimas líneas del log en Consola y logs para ver qué pasó antes de que se detuviera.",
    "prob_mod_probable": "Probablemente lo causa: {title}", "prob_mod_unlisted": "Carpeta de mod “{title}” (no está en tu lista)",
    "prob_mod_off": "Ya está desactivado", "prob_no_mod": "No se pudo saber qué mod es. Puede venir del propio juego.",
    "prob_times": "×{n}", "prob_examples": "Ejemplos", "btn_disable_mod": "Desactivar este mod",
    "btn_rescan": "Buscar de nuevo", "btn_copy_report": "Copiar informe", "toast_report_copied": "Informe copiado",
    "toast_mod_disabled": "{title} está desactivado. Ve a Mods y pulsa Aplicar y reiniciar.",
    "prob_banner": "El log del servidor muestra {n} cosa(s) para revisar.", "prob_see": "Ver problemas",
    "prob_container": "Servidor del juego", "prob_mods": "Mods", "prob_logs": "Log del servidor",
}
TEXTS = {"en": EN, "es": ES}
MONTHS = {"en": "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),
          "es": "ene feb mar abr may jun jul ago sep oct nov dic".split()}

# Friendly names (and Spanish descriptions) for common options. Others show their own name.
OPTION_TEXT = {
    "PublicName": ("Public name", "Nombre público", "El nombre que ven los jugadores en la lista."),
    "PublicDescription": ("Description", "Descripción", "Texto que se ve en la lista de servidores."),
    "Password": ("Join password", "Contraseña para entrar", "Vacío = cualquiera con la IP puede entrar."),
    "MaxPlayers": ("Max players", "Máximo de jugadores", "Cuántos pueden estar conectados a la vez."),
    "Public": ("Show in the public list", "Visible en la lista pública", "Si está apagado, entran igual por IP."),
    "Open": ("Open server", "Servidor abierto", "Apagado = solo entran cuentas que ya existen."),
    "AutoCreateUserInWhiteList": ("Create account on first join", "Crear cuenta al entrar por primera vez", ""),
    "PVP": ("PvP", "PvP", "Los jugadores se pueden hacer daño entre sí."),
    "PauseEmpty": ("Pause when empty", "Pausar cuando no hay nadie", "El tiempo del juego se detiene sin jugadores."),
    "SleepAllowed": ("Sleeping allowed", "Se permite dormir", "Los jugadores pueden dormir en camas."),
    "SleepNeeded": ("Sleep needed", "Dormir es necesario", "Los jugadores se cansan y tienen que dormir."),
    "AnnounceDeath": ("Announce deaths", "Anunciar muertes", "Avisa en el chat cuando alguien muere."),
    "GlobalChat": ("Global chat", "Chat global", "Todos pueden hablar en el chat general."),
    "ServerWelcomeMessage": ("Welcome message", "Mensaje de bienvenida", "Lo ven los jugadores al entrar."),
    "VoiceEnable": ("Voice chat", "Chat de voz", "Permite hablar por micrófono."),
    "SaveWorldEveryMinutes": ("Save the world every (minutes)", "Guardar el mundo cada (minutos)", "0 = solo al apagar."),
    "HoursForLootRespawn": ("Hours for loot to respawn", "Horas para que reaparezca el loot", "0 = el loot no reaparece."),
    "PingLimit": ("Ping limit", "Límite de ping", "Expulsa a quien supere este ping. 0 = sin límite."),
    "NoFire": ("No fire", "Sin fuego", "El fuego no se propaga."),
    "SpawnPoint": ("Spawn point", "Punto de aparición", "Coordenadas x,y,z. 0,0,0 = las del mapa."),
    "PlayerSafehouse": ("Player safehouses", "Refugios de jugadores", "Los jugadores pueden reclamar una casa."),
    "AdminSafehouse": ("Only admins create safehouses", "Solo admins crean refugios", ""),
    "Faction": ("Factions", "Facciones", "Los jugadores pueden crear facciones."),
    "SafetySystem": ("PvP safety system", "Sistema de seguridad PvP", "Cada jugador decide si se le puede atacar."),
    "MaxAccountsPerUser": ("Accounts per Steam user", "Cuentas por usuario de Steam", "0 = sin límite."),
    "Zombies": ("Zombie count", "Cantidad de zombis", "Población general del mapa."),
    "Distribution": ("Zombie distribution", "Distribución de zombis", "Más en las ciudades o repartidos."),
    "Speed": ("Zombie speed", "Velocidad de los zombis", "Cómo se mueven."),
    "Strength": ("Zombie strength", "Fuerza de los zombis", ""),
    "Toughness": ("Zombie toughness", "Resistencia de los zombis", ""),
    "Transmission": ("Infection", "Contagio", "Cómo se transmite la infección."),
    "Mortality": ("Time to die when infected", "Tiempo hasta morir infectado", ""),
    "Reanimate": ("Time to reanimate", "Tiempo hasta revivir", ""),
    "Cognition": ("Zombie intelligence", "Inteligencia de los zombis", "Si abren puertas o rompen ventanas."),
    "Memory": ("Zombie memory", "Memoria de los zombis", "Cuánto te recuerdan al perderte de vista."),
    "Sight": ("Zombie sight", "Vista de los zombis", ""), "Hearing": ("Zombie hearing", "Oído de los zombis", ""),
    "DayLength": ("Day length", "Duración del día", "Horas reales por día del juego."),
    "StartMonth": ("Start month", "Mes de inicio", ""), "StartDay": ("Start day", "Día de inicio", ""),
    "StartTime": ("Start time", "Hora de inicio", ""), "StartYear": ("Start year", "Año de inicio", ""),
    "WaterShut": ("Water shut-off", "Corte de agua", "Cuándo se corta el agua."),
    "ElecShut": ("Power shut-off", "Corte de luz", "Cuándo se va la electricidad."),
    "WaterShutModifier": ("Days until water shut-off", "Días hasta el corte de agua", ""),
    "ElecShutModifier": ("Days until power shut-off", "Días hasta el corte de luz", ""),
    "FoodLoot": ("Food loot", "Loot de comida", ""), "WeaponLoot": ("Weapon loot", "Loot de armas", ""),
    "OtherLoot": ("Other loot", "Otro loot", ""), "XpMultiplier": ("XP multiplier", "Multiplicador de experiencia", "1 = normal."),
    "StarterKit": ("Starter kit", "Kit inicial", "Empezar con una mochila básica."),
    "AllowMiniMap": ("Mini map", "Minimapa", "Permitir el minimapa en pantalla."),
    "EnableVehicles": ("Vehicles", "Vehículos", "Hay autos en el mundo."),
    "CarSpawnRate": ("Car spawn rate", "Cantidad de autos", ""),
    "Nutrition": ("Nutrition", "Nutrición", "Hay que cuidar lo que se come."),
}


def pick(request) -> str:
    code = request.cookies.get("lang")
    if code in LANGS:
        return code
    best = request.accept_languages.best_match(list(LANGS))
    if best:
        return best
    saved = store.read_json(config.DATA / "settings.json", {}).get("lang")
    return saved if saved in LANGS else "en"


def t(lang: str, key: str, **kw) -> str:
    text = TEXTS.get(lang, EN).get(key) or EN.get(key) or key
    if kw:
        try:
            return text.format(**kw)
        except (KeyError, IndexError, ValueError):
            return text
    return text


def js_strings(lang: str) -> dict:
    return {**EN, **TEXTS.get(lang, {})}


def _dt(value):
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=config.TZ)
    try:
        d = datetime.fromisoformat(str(value))
        return d if d.tzinfo else d.replace(tzinfo=config.TZ)
    except ValueError:
        return None


def fmt_dur(secs) -> str:
    try:
        secs = int(secs or 0)
    except (TypeError, ValueError):
        return "—"
    m = secs // 60
    if m < 1:
        return "< 1 m"
    if m < 60:
        return f"{m} m"
    h, m = divmod(m, 60)
    if h < 48:
        return f"{h} h {m} m" if m else f"{h} h"
    d, h = divmod(h, 24)
    return f"{d} d {h} h"


def fmt_time(value) -> str:
    d = _dt(value)
    return d.astimezone(config.TZ).strftime("%H:%M") if d else "—"


def fmt_when(lang: str, value) -> str:
    d = _dt(value)
    if not d:
        return "—"
    d = d.astimezone(config.TZ)
    today = datetime.now(config.TZ).date()
    if d.date() == today:
        day = t(lang, "today")
    elif d.date() == today - timedelta(days=1):
        day = t(lang, "yesterday")
    else:
        day = f"{d.day} {MONTHS.get(lang, MONTHS['en'])[d.month - 1]}"
        if d.year != today.year:
            day += f" {d.year}"
    return f"{day} {d:%H:%M}"


def fmt_ago(lang: str, value) -> str:
    d = _dt(value)
    if not d:
        return "—"
    secs = (datetime.now(config.TZ) - d).total_seconds()
    if secs < 60:
        return t(lang, "just_now")
    if secs < 3600:
        return t(lang, "ago_min", n=int(secs // 60))
    if secs < 86400 * 2:
        return t(lang, "ago_h", n=int(secs // 3600))
    return t(lang, "ago_d", n=int(secs // 86400))


def _human(key: str) -> str:
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", key).replace("_", " ").strip()


def label(lang: str, item: dict) -> dict:
    name = item.get("name", "")
    txt = OPTION_TEXT.get(name)
    if txt:
        lbl = txt[0] if lang == "en" else txt[1]
        helptext = item.get("help") if lang == "en" else (txt[2] or item.get("help", ""))
    else:
        lbl, helptext = _human(name), item.get("help", "")
    return {"label": lbl, "help": helptext or ""}


def activity_view(lang: str, a: dict) -> dict:
    params = dict(a.get("params", {}))
    if "secs" in params:
        params["dur"] = fmt_dur(params.pop("secs"))
    if "kind" in params:
        params["kind"] = t(lang, "kind_" + params["kind"]).lower()
    if "role" in params:
        params["role"] = t(lang, "role_" + params["role"])
    text = t(lang, a.get("key", ""), **params)
    if lang == "en" and a.get("key") == "act_backup":
        text = text[0].upper() + text[1:]
    return {"text": text, "color": activity.COLORS.get(a.get("kind"), "grey"), "when": a.get("ts")}
