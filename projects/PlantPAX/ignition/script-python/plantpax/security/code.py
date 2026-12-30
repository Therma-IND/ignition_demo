"""PlantPAX faceplate security: maps FTView Process Library security codes to Ignition roles.

Roles are tiered: Operator < Maintenance < Engineer < Administrator. A user with a higher role can do
everything a lower role can. Change LEVEL_FOR_CODE to move a function to another role.
Used by every faceplate: view.custom.Sec = plantpax.security.perms({session.props.auth.user.roles}).
"""

ROLE_LEVEL = {'Operator': 1, 'Maintenance': 2, 'Engineer': 3, 'Administrator': 4}

# FTView security code (HMI tag Security\<code>) -> minimum role level
LEVEL_FOR_CODE = {
	'EnterOperSettings': 1,       # operator setpoints, e.g. P_ValveC CV (assumed, confirm)
	'OperateEquipment': 1,        # clear capture, operator commands
	'AlarmAck': 1,                # acknowledge / reset alarms
	'AlarmShelve': 1,             # shelve / unshelve
	'OverrideInputs': 2,          # substitute PV
	'EnableSimulation': 2,        # simulation, test alarm
	'DeviceConfigThresholds': 2,  # alarm thresholds / deadbands
	'DeviceConfigLimits': 2,      # gate delays
	'DeviceConfigTimers': 2,      # debounce / timers
	'DeviceConfigFailTimers': 2,
	'AlarmDisable': 2,            # enable / disable alarm
	'BypassFeedback': 2,          # motor: Use Run Feedback (user decision 2026-12-30)
	'BypassInterlocks': 2,        # motor: bypass bypassable interlocks / permissives
	'CmdSrcOperProg': 1,          # P_CmdSrc: Program / Operator / Lock / External (assumed, confirm)
	'CmdSrcMaint': 2,             # P_CmdSrc: acquire / release Maintenance (assumed, confirm)
	'CmdSrcOutOfService': 2,      # P_CmdSrc: out of service (assumed, confirm)
	'DeviceConfigBehavior': 3,    # advanced engineering settings
	'DeviceConfigHMI': 3,         # description / label / tag / state text
	'AlarmConfig': 3,             # alarm severity and configuration
	'ConfigSecurity': 3,          # security area
}


def level(roles):
	best = 0
	for r in (roles or []):
		best = max(best, ROLE_LEVEL.get(str(r), 0))
	return best


def perms(roles):
	"""Return {code: bool} for the given role list."""
	lv = level(roles)
	return dict((code, lv >= need) for code, need in LEVEL_FOR_CODE.items())
