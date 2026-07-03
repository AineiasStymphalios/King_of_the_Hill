#	FILE:	 King_of_the_Hill.py
#	AUTHOR:	 Aineias the Stymphalian


from CvPythonExtensions import *
import CvUtil
import CvMapGeneratorUtil
import sys
from CvMapGeneratorUtil import MultilayeredFractal
import math
from CvMapGeneratorUtil import BonusBalancer
balancer = BonusBalancer()

# Cache for starting plots
_START_PLOT_MAP = None

def debugLog(msg):
	"Write message to PythonDbg.log"
	try:
		CyPythonMgr().logMsg(msg)
	except:
		print msg	# fallback

def getDescription():
	desc = "Intended for multiplayer teamer games."
	desc += "Recommended sizes:  (TBD) Tiny for 2v2, Small for 3v3, Standard for 4v4."
	return desc

def isAdvancedMap():
	"This map should show up in simple mode"
	return 1

def getNumCustomMapOptions():
	return 11

def getCustomMapOptionName(argsList):
	[iOption] = argsList
	if iOption == 0:
		return "Climate Details"
	elif iOption == 1:
		return "World Wrap"
	elif iOption == 2:
		return "Geography"
	elif iOption == 3:
		return "Land Bridge"
	elif iOption == 4:
		return "Team Start"
	elif iOption == 5:
		return "Teamer Resource Balancing"
	elif iOption == 6:
		return "Debug Signs"
	elif iOption == 7:
		return "Land Food Across Map"
	elif iOption == 8:
		return "Land Food on Starts"
	elif iOption == 9:
		return "Reveal Start Area Radius"
	elif iOption == 10:
		return "Strategic Resources Near Starts"
	return ""

def getNumCustomMapOptionValues(argsList):
	[iOption] = argsList
	if iOption == 0: return 2 # Climate Details
	elif iOption == 1: return 3 # World Wrap
	elif iOption == 2: return 2 # Geography
	elif iOption == 3: return 3 # Land Bridge
	elif iOption == 4: return 3 # Team Start
	elif iOption == 5: return 2 # Semistrategic resources
	elif iOption == 6: return 2 # Debug Signs
	elif iOption == 7: return 4 # Land Food Across Map
	elif iOption == 8: return 4 # Land Food on Starts
	elif iOption == 9: return 4 # Reveal Start Area Radius
	elif iOption == 10: return 3 # Strategic Resources Near Starts
	return 0

def getCustomMapOptionDescAt(argsList):
	[iOption, iSelection] = argsList
	if iOption == 0: 
		if iSelection == 0: return "Jungle-Tundra-Jungle"
		return "Tundra-Jungle-Tundra"
	elif iOption == 1: # Wrap
		if iSelection == 0: return "Flat"
		elif iSelection == 1: return "Wrap X"
		return "Wrap X & Y"
	elif iOption == 2: # Geography
		if iSelection == 0: return "Water Ring"
		return "Mountain Ring"
	elif iOption == 3: # Land Bridge
		if iSelection == 0: return "Disabled"
		elif iSelection == 1: return "Land Bridge"
		return "Sunken Land Bridge"
	elif iOption == 4: # Team Start
		if iSelection == 0: return "Disabled"
		elif iSelection == 1: return "Inside vs Outside"
		return "East vs West"
	elif iOption == 5: # TeamerBalancing
		if iSelection == 0: return "Disabled"
		return "Enabled"
	elif iOption == 6: # Debug Signs
		if iSelection == 0: return "Disabled"
		return "Enabled"
	elif iOption == 7: # Land Food Across Map
		if iSelection == 0: return "Disabled"
		elif iSelection == 1: return "1 per 4x4 tiles"
		elif iSelection == 2: return "1 per 5x5 tiles"
		return "1 per 6x6 tiles"
	elif iOption == 8: # Land Food on Starts
		if iSelection == 0: return "Disabled"
		elif iSelection == 1: return "At least 1"
		elif iSelection == 2: return "At least 2"
		return "At least 3"
	elif iOption == 9: # Reveal Start Area Radius
		if iSelection == 0: return "Disabled"
		elif iSelection == 1: return "Radius 2"
		elif iSelection == 2: return "Radius 3"
		return "Radius 4"
	elif iOption == 10: # Strategic Resources Near Starts
		if iSelection == 0: return "Disabled"
		elif iSelection == 1: return "Ensure Iron + Copper OR Horse"
		return "Ensure Iron + Copper + Horse"
	return ""

def getCustomMapOptionDefault(argsList):
	[iOption] = argsList
	if iOption == 0: # Climate Details
		return 1
	elif iOption == 1: # Wrap
		return 0
	elif iOption == 2: # Geography
		return 0
	elif iOption == 3: # Land Bridge
		return 1
	elif iOption == 4: # Team Start:
		return 1
	elif iOption == 5: # TeamerBalancing
		return 1
	elif iOption == 6: # Debug Signs
		return 0
	elif iOption == 7: # Land Food Across Map
		return 2
	elif iOption == 8: # Land Food on Starts
		return 1
	elif iOption == 9: # Reveal Start Area Radius
		return 0
	elif iOption == 10: # Strategic Resources Near Starts
		return 1
	return 0

########################################
# Starting Plot
########################################

# Global variables for Team Start
bTeamPlacement = False
teamHalfMap = {}
northThreshold = 0	 # y >= this is north
southThreshold = 0	 # y < this is south
_START_PLOT_MAP = None
TEAM_REGION_INSIDE_HILL_RING = 20
TEAM_REGION_OUTSIDE_SEA = 21
TEAM_REGION_OUTSIDE_SEA_WEST = 22
TEAM_REGION_OUTSIDE_SEA_EAST = 23

def _get_sea_size_change():
	gc = CyGlobalContext()
	map = CyMap()
	iRawSeaLevelChange = gc.getSeaLevelInfo(map.getSeaLevel()).getSeaLevelChange()
	if iRawSeaLevelChange > 0:
		return 0.1
	elif iRawSeaLevelChange < 0:
		return -0.1
	return 0.0

def _plot_in_ellipse(iX, iY, fCenterX, fCenterY, fWidth, fHeight, iW, iH):
	center_x = fCenterX * iW
	center_y = fCenterY * iH
	radius_x = (fWidth / 2.0) * iW
	radius_y = (fHeight / 2.0) * iH
	if radius_x <= 0.0 or radius_y <= 0.0:
		return False
	dx = (float(iX) + 0.5) - center_x
	dy = (float(iY) + 0.5) - center_y
	return ((dx * dx) / (radius_x * radius_x)) + ((dy * dy) / (radius_y * radius_y)) <= 1.0

def _plot_in_team_start_region(pPlot, region, iW, iH):
	iX = pPlot.getX()
	iY = pPlot.getY()
	gc = CyGlobalContext()
	m = CyMap()
	iRawSeaLevelChange = gc.getSeaLevelInfo(m.getSeaLevel()).getSeaLevelChange()
	fSeaSizeChange = 0.0
	if iRawSeaLevelChange > 0:
		fSeaSizeChange = 0.1
	elif iRawSeaLevelChange < 0:
		fSeaSizeChange = -0.2
	
	
	if region == TEAM_REGION_INSIDE_HILL_RING:
		return _plot_in_ellipse(iX, iY, 0.500, 0.500, 0.35, 0.35, iW, iH)
	elif region == TEAM_REGION_OUTSIDE_SEA:
		return not _plot_in_ellipse(iX, iY, 0.500, 0.500, 0.8 + fSeaSizeChange, 0.85 + fSeaSizeChange, iW, iH)
	elif region == TEAM_REGION_OUTSIDE_SEA_WEST:
		if iX >= int(iW * 0.3):
			return False
		return not _plot_in_ellipse(iX, iY, 0.500, 0.500, 0.8 + fSeaSizeChange, 0.85 + fSeaSizeChange, iW, iH)
	elif region == TEAM_REGION_OUTSIDE_SEA_EAST:
		if iX < int(iW * 0.7):
			return False
		return not _plot_in_ellipse(iX, iY, 0.500, 0.500, 0.8 + fSeaSizeChange, 0.85 + fSeaSizeChange, iW, iH)
	return True

def _is_ellipse_team_region(region):
	return region == TEAM_REGION_INSIDE_HILL_RING or region == TEAM_REGION_OUTSIDE_SEA or region == TEAM_REGION_OUTSIDE_SEA_WEST or region == TEAM_REGION_OUTSIDE_SEA_EAST

def beforeGeneration():
	global bTeamPlacement, teamHalfMap, northThreshold, southThreshold, _START_PLOT_MAP
	gc = CyGlobalContext()
	map = CyMap()
	_START_PLOT_MAP = None

	print "=== beforeGeneration START ==="
	activeTeams = []
	for i in range(gc.getMAX_CIV_PLAYERS()):
		pPlayer = gc.getPlayer(i)
		if pPlayer.isEverAlive():
			iTeam = pPlayer.getTeam()
			if iTeam not in activeTeams:
				activeTeams.append(iTeam)
	
	activeTeams.sort() # Sorted list ensures consistent mapping
	numTeams = len(activeTeams)
	teamStartOption = map.getCustomMapOption(4)

	bTeamPlacement = False
	teamHalfMap.clear()

	# Inside vs Outside supports multiple teams; East vs West is two-team only.
	if (teamStartOption == 1 and numTeams >= 2) or (teamStartOption == 2 and numTeams == 2):
		bTeamPlacement = True
		iH = map.getGridHeight()
		
		# 1. Assign fixed regions by sorted team id.
		if teamStartOption == 1:
			regions = [TEAM_REGION_INSIDE_HILL_RING]
			for i in range(1, numTeams):
				regions.append(TEAM_REGION_OUTSIDE_SEA)
		else:
			regions = [TEAM_REGION_OUTSIDE_SEA_WEST, TEAM_REGION_OUTSIDE_SEA_EAST]
		southThreshold = int(iH * 0.4)
		northThreshold = int(iH * 0.6)
		
		# 2. Assign the regions to the sorted team list.
		for i in range(numTeams):
			targetTeam = activeTeams[i]
			assignedRegion = regions[i]
			teamHalfMap[targetTeam] = assignedRegion
			print "Team %d assigned to Region %d" % (targetTeam, assignedRegion)
			
	print "=== beforeGeneration END ==="

def _get_team_region_bounds(region, iW, iH):
	xMin, xMax = 2, iW - 2
	yMin, yMax = 2, iH - 2
	iEdgeBuffer = 3

	if region == TEAM_REGION_OUTSIDE_SEA_WEST:
		xMax = int(iW * 0.3)
		if xMax > iW - 1 - iEdgeBuffer:
			xMax = iW - 1 - iEdgeBuffer
		return (xMin, xMax, yMin, yMax)
	elif region == TEAM_REGION_OUTSIDE_SEA_EAST:
		xMin = int(iW * 0.7)
		if xMin < iEdgeBuffer:
			xMin = iEdgeBuffer
		return (xMin, xMax, yMin, yMax)

	if _is_ellipse_team_region(region):
		return (xMin, xMax, yMin, yMax)

	if region == 0:
		yMin = northThreshold
		yMax = iH - 1 - iEdgeBuffer
	elif region == 1:
		yMin = iEdgeBuffer
		yMax = southThreshold
	elif region == 2:
		xMax = int(iW * 0.2)
	elif region == 3:
		xMin = int(iW * 0.8)
	elif region == 10 or region == 11:
		yMax = int(iH * 0.3)
	elif region == 12 or region == 13:
		yMin = int(iH * 0.7)

	if region == 10 or region == 12:
		xMax = int(iW * 0.3)
	elif region == 11 or region == 13:
		xMin = int(iW * 0.7)

	if xMin < 4: xMin = 4
	if xMax > iW - 5: xMax = iW - 5
	if region == 0 or region == 1:
		if yMin < 0: yMin = 0
		if yMax > iH - 1: yMax = iH - 1
		if yMin > yMax:
			yMin = yMax
	else:
		if yMin < 2: yMin = 2
		if yMax > iH - 3: yMax = iH - 3

	return (xMin, xMax, yMin, yMax)

def _get_largest_land_area_in_bounds(map, xMin, xMax, yMin, yMax):
	areaCounts = {}
	bestAreaID = -1
	bestCount = 0

	for x in range(xMin, xMax + 1):
		for y in range(yMin, yMax + 1):
			pPlot = map.plot(x, y)
			if pPlot.isWater() or pPlot.isPeak(): continue
			iArea = pPlot.getArea()
			if not areaCounts.has_key(iArea):
				areaCounts[iArea] = 0
			areaCounts[iArea] += 1
			if areaCounts[iArea] > bestCount:
				bestCount = areaCounts[iArea]
				bestAreaID = iArea

	return bestAreaID

def _is_prohibited_start_bonus(pPlot, gc):
	ProhibitedStartBonusIDs = ['BONUS_WHEAT', 'BONUS_RICE', 'BONUS_CORN', 'BONUS_COW', 'BONUS_SHEEP', 'BONUS_PIG', 'BONUS_DEER']

	iBonus = pPlot.getBonusType(-1)
	if iBonus == -1:
		return False
	for bonusName in ProhibitedStartBonusIDs:
		iProhibited = gc.getInfoTypeForString(bonusName)
		if iProhibited != -1 and iBonus == iProhibited:
			return True
	return False

def _assign_all_starting_plots():
	gc = CyGlobalContext()
	map = CyMap()
	mapRand = gc.getGame().getMapRand()
	iW = map.getGridWidth()
	iH = map.getGridHeight()
	
	# 1. Group players by Team
	teamPlayersMap = {}
	for i in range(gc.getMAX_CIV_PLAYERS()):
		pPlayer = gc.getPlayer(i)
		if pPlayer.isEverAlive():
			tID = pPlayer.getTeam()
			if not teamPlayersMap.has_key(tID):
				teamPlayersMap[tID] = []
			teamPlayersMap[tID].append(i)

	sortedTeams = teamPlayersMap.keys()
	sortedTeams.sort()

	assignments = {}
	assigned_plots = []

	for tID in sortedTeams:
		teamPlayers = teamPlayersMap[tID]
		numInTeam = len(teamPlayers)
		region = teamHalfMap.get(tID, -1)
		(teamXMin, teamXMax, teamYMin, teamYMax) = _get_team_region_bounds(region, iW, iH)
		if _is_ellipse_team_region(region):
			teamAreaID = -1
		else:
			teamAreaID = _get_largest_land_area_in_bounds(map, teamXMin, teamXMax, teamYMin, teamYMax)

		if _is_ellipse_team_region(region):
			availXMin = teamXMin
			availXMax = teamXMax
			availYMin = teamYMin
			availYMax = teamYMax
		elif region == 0 or region == 1:
			availXMin = teamXMin
			availXMax = teamXMax
			availYMin = teamYMin
			availYMax = teamYMax
		else:
			availXMin = teamXMin + 3
			availXMax = teamXMax - 3
			availYMin = teamYMin + 3
			availYMax = teamYMax - 3
		if availXMin > availXMax:
			availXMin = teamXMin
			availXMax = teamXMax
		if availYMin > availYMax:
			availYMin = teamYMin
			availYMax = teamYMax
		if availXMin < 0: availXMin = 0
		if availXMax > iW - 1: availXMax = iW - 1
		if availYMin < 0: availYMin = 0
		if availYMax > iH - 1: availYMax = iH - 1
		
		# RANDOMIZE SLICES
		# We create a list of indices and shuffle them to assign horizontal positions
		sliceOrder = []
		for s in range(numInTeam):
			sliceOrder.append(s)
		
		for i in range(numInTeam):
			j = mapRand.get(numInTeam, "Shuffle Slices")
			temp = sliceOrder[i]
			sliceOrder[i] = sliceOrder[j]
			sliceOrder[j] = temp

		# 2. Process each player in the team
		for i in range(numInTeam):
			playerID = teamPlayers[i]
			player = gc.getPlayer(playerID)
			player.AI_updateFoundValues(True)

			# --- SEARCH BOX CALCULATION ---
			xMin, xMax = availXMin, availXMax
			yMin, yMax = availYMin, availYMax

			sliceIdx = sliceOrder[i]
			fullXMin, fullXMax = xMin, xMax
			fullYMin, fullYMax = yMin, yMax
			if _is_ellipse_team_region(region):
				fullXMin = availXMin
				fullXMax = availXMax
				fullYMin = availYMin
				fullYMax = availYMax
				xMin = fullXMin
				xMax = fullXMax
				yMin = fullYMin
				yMax = fullYMax
			elif region == 2 or region == 3:
				sliceHeight = (availYMax - availYMin) / numInTeam
				fullYMin = availYMin + (sliceIdx * sliceHeight)
				fullYMax = fullYMin + sliceHeight
				fullXMin = availXMin
				fullXMax = availXMax
				xMin = fullXMin
				xMax = fullXMax
				yMin = fullYMin
				yMax = fullYMax
				if sliceHeight > 8:
					iSliceMargin = 4
					yMin = fullYMin + iSliceMargin
					yMax = fullYMax - iSliceMargin
			else:
				sliceWidth = (availXMax - availXMin) / numInTeam
				fullXMin = availXMin + (sliceIdx * sliceWidth)
				fullXMax = fullXMin + sliceWidth
				if fullXMin == teamXMin:
					fullXMin += 3
				if fullXMax == teamXMax:
					fullXMax -= 3
				fullYMin = availYMin
				fullYMax = availYMax
				xMin = fullXMin
				xMax = fullXMax
				yMin = fullYMin
				yMax = fullYMax
				if sliceWidth > 8:
					iSliceMargin = 4
					xMin = fullXMin + iSliceMargin
					xMax = fullXMax - iSliceMargin

			# Clamp without adding overlap between teammate slices.
			if xMin < 0: xMin = 0
			if xMax > iW - 1: xMax = iW - 1
			if yMin < 0: yMin = 0
			if yMax > iH - 1: yMax = iH - 1
			if fullXMin < 0: fullXMin = 0
			if fullXMax > iW - 1: fullXMax = iW - 1
			if fullYMin < 0: fullYMin = 0
			if fullYMax > iH - 1: fullYMax = iH - 1

			searchBoxes = [(xMin, xMax, yMin, yMax)]
			if region == 2 or region == 3:
				if fullXMin != xMin or fullXMax != xMax or fullYMin != yMin or fullYMax != yMax:
					searchBoxes.append((fullXMin, fullXMax, fullYMin, fullYMax))

			# 3. Best Plot Search
			plotAssigned = False
			for (searchXMin, searchXMax, searchYMin, searchYMax) in searchBoxes:
				currentMinDist = 10
				while currentMinDist >= 5 and not plotAssigned:
					bestVal, bestPlot = -1, None
					for x in range(searchXMin, searchXMax + 1):
						for y in range(searchYMin, searchYMax + 1):
							pPlot = map.plot(x, y)
							if not _plot_in_team_start_region(pPlot, region, iW, iH): continue
							if pPlot.isWater() or pPlot.isPeak(): continue
							if teamAreaID != -1 and pPlot.getArea() != teamAreaID: continue
							if _is_prohibited_start_bonus(pPlot, gc): continue
							
							tooClose = False
							for (ax, ay) in assigned_plots:
								if plotDistance(x, y, ax, ay) < currentMinDist:
									tooClose = True
									break
							if tooClose: continue
							
							val = pPlot.getFoundValue(playerID)
							if region == 2 or region == 3:
								iEdgeDist = min(y - fullYMin, fullYMax - y)
								if iEdgeDist < 0: iEdgeDist = 0
								val -= (10 - min(10, iEdgeDist)) * 8
							elif region == 0 or region == 1:
								iEdgeDist = min(x - fullXMin, fullXMax - x)
								if iEdgeDist < 0: iEdgeDist = 0
								val -= (10 - min(10, iEdgeDist)) * 8
							if val > bestVal:
								bestVal, bestPlot = val, pPlot
					
					if bestPlot is not None:
						assignments[playerID] = map.plotNum(bestPlot.getX(), bestPlot.getY())
						assigned_plots.append((bestPlot.getX(), bestPlot.getY()))
						plotAssigned = True
					else:
						currentMinDist -= 1
				if plotAssigned: break
			
			# Emergency Fallback
			if not plotAssigned:
				for x in range(fullXMin, fullXMax + 1):
					for y in range(fullYMin, fullYMax + 1):
						pPlot = map.plot(x, y)
						if not _plot_in_team_start_region(pPlot, region, iW, iH): continue
						if not pPlot.isWater() and not pPlot.isPeak():
							if teamAreaID != -1 and pPlot.getArea() != teamAreaID: continue
							if _is_prohibited_start_bonus(pPlot, gc): continue
							tooClose = False
							for (ax, ay) in assigned_plots:
								if plotDistance(x, y, ax, ay) < 5:
									tooClose = True
									break
							if tooClose: continue
							assignments[playerID] = map.plotNum(x, y)
							assigned_plots.append((x, y))
							plotAssigned = True
							break
					if plotAssigned: break
					
	return assignments

def findStartingPlot(argsList):
	global bTeamPlacement, _START_PLOT_MAP
	playerID = argsList[0]
	gc = CyGlobalContext()
	player = gc.getPlayer(playerID)
	
	leaderName = "Unknown"
	if player.isEverAlive():
		leaderName = player.getName()
		
	print "findStartingPlot called for %s (player %d), bTeamPlacement=%s" % (leaderName, playerID, bTeamPlacement)

	# Revert to standard logic if Team Placement turned off or invalid team sizes
	if not bTeamPlacement:
		print "Team placement off, returning -1"
		return -1

	if _START_PLOT_MAP is None:
		print "Generating start plot cache"
		_START_PLOT_MAP = _assign_all_starting_plots()

	result = _START_PLOT_MAP.get(playerID, -1)
	print "Returning plot %d for %s" % (result, leaderName)
	return result

def normalizeStartingPlotLocations():
	"""
	By default, the C++ DLL will shuffle players among the chosen starting 
	plots to balance yields or group teams according to its own hardcoded logic.
	We must override this function to prevent the DLL from swapping our players 
	after we carefully assigned them to the North/South halves.
	"""
	global bTeamPlacement
	
	if bTeamPlacement:
		# Do NOT call CyPythonMgr().allowDefaultImpl()
		# By doing nothing here, we completely disable the C++ shuffling.
		# Players will spawn exactly on the plots assigned in findStartingPlot.
		return None
	else:
		# If team placement is off, let the C++ engine balance starting plots normally
		CyPythonMgr().allowDefaultImpl()
		return None

#
def minStartingDistanceModifier():
	numPlrs = CyGlobalContext().getGame().countCivPlayersEverAlive()
	if numPlrs	<= 18:
		return -95
	else:
		return -50

########################################
# Map Properties
########################################
def getWrapX():
	map = CyMap()
	return (map.getCustomMapOption(1) == 1 or map.getCustomMapOption(1) == 2)

def getWrapY():
	map = CyMap()
	return (map.getCustomMapOption(1) == 2)
	

def getTopLatitude():
	return 60
def getBottomLatitude():
	return -60

def getGridSize(argsList):
	"Because this is such a land-heavy map, override getGridSize() to make the map smaller"
	grid_sizes = {
		WorldSizeTypes.WORLDSIZE_DUEL:		(6,4),
		WorldSizeTypes.WORLDSIZE_TINY:		(8,5),
		WorldSizeTypes.WORLDSIZE_SMALL:		(10,6),
		WorldSizeTypes.WORLDSIZE_STANDARD:	(12,7),
		WorldSizeTypes.WORLDSIZE_LARGE:		(13,8),
		WorldSizeTypes.WORLDSIZE_HUGE:		(14,9),
	}

	if (argsList[0] == -1): # (-1,) is passed to function on loads
		return []
	[eWorldSize] = argsList
	return grid_sizes[eWorldSize]



########################################
# Plot Generation
########################################
class GeometricMultiFractal(CvMapGeneratorUtil.MultilayeredFractal):
	"""
	Fractal generator supporting geometric masking and rotation.
	Shapes: RECT, ELLIPSE, ISOTRI.
	"""
	def getReducedEdgeWaterThreshold(self, r_type, water_prc, iWaterThreshold, iWaterThresholds,
	                                 rx, ry, invRxSq, invRySq, radius_x, radius_y,
	                                 height_tiles, b_dist, v_dist, max_rx, bIsSubtractive):
		# shape_fill runs from 0.0 at center to 1.0 at edge.
		# CenterInner/Outer set center range; higher values spread it outward. Multiplier sets strength.
		# EdgeInner/Outer set taper range; higher values tighten it to the edge. Multiplier sets strength.
		# IsotriEdgeBand sets triangular taper depth; lower values tighten it to the edge.
		fCenterInner = 0.0
		fCenterOuter = 0.3
		fCenterMultiplier = 2.0
		fEdgeInner = 0.80
		fEdgeOuter = 1.00
		fEdgeMultiplier = 3.0
		fIsotriEdgeBand = 0.20
		edgeStrength = 0.0
		centerStrength = 0.0
		shape_fill = 0.0
		if r_type == "ELLIPSE":
			shape_fill = math.sqrt((rx*rx * invRxSq) + (ry*ry * invRySq))
		elif r_type == "ISOTRI":
			edgeBand = min(radius_x, height_tiles) * fIsotriEdgeBand
			edgeMargin = min(ry + b_dist, v_dist - ry, max_rx - abs(rx))
			if edgeBand <= 0:
				shape_fill = 1.0
			else:
				shape_fill = 1.0 - (edgeMargin / edgeBand)
		else:
			if radius_x > 0: shape_fill = abs(rx) / radius_x
			if radius_y > 0:
				y_fill = abs(ry) / radius_y
				if y_fill > shape_fill: shape_fill = y_fill
		if shape_fill < fCenterInner:
			centerStrength = 1.0 * fCenterMultiplier
		elif shape_fill < fCenterOuter:
			if fCenterOuter > fCenterInner:
				centerStrength = ((fCenterOuter - shape_fill) / (fCenterOuter - fCenterInner)) * fCenterMultiplier
		if shape_fill > fEdgeInner:
			if fEdgeOuter > fEdgeInner:
				edgeStrength = ((shape_fill - fEdgeInner) / (fEdgeOuter - fEdgeInner)) * fEdgeMultiplier
		if edgeStrength > 1.0: edgeStrength = 1.0
		if centerStrength > 1.0: centerStrength = 1.0
		if edgeStrength > 0.0:
			if bIsSubtractive:
				iLocalWaterPercent = int(water_prc * (1.0 - edgeStrength))
			else:
				iLocalWaterPercent = water_prc + int((100 - water_prc) * edgeStrength)
			return iWaterThresholds[iLocalWaterPercent]
		elif centerStrength > 0.0:
			if bIsSubtractive:
				iLocalWaterPercent = water_prc + int((100 - water_prc) * centerStrength)
			else:
				iLocalWaterPercent = int(water_prc * (1.0 - centerStrength))
			return iWaterThresholds[iLocalWaterPercent]

		return iWaterThreshold

	def generatePlotsByRegion(self, region_data):
		sea = 0 
		
		# Define Terrain Profiles: (HillDensity%, PeakDensity%_of_Hills)
		terrain_profiles = {
			"flat":			(15, 1),
			"plateau":		(60, 25),
			"highland":		(75, 40),
			"alpine":		(95, 70),
			"default":		(30, 20)
		}
		
		gc = CyGlobalContext()
		m = CyMap()
		iRocky = gc.getInfoTypeForString("CLIMATE_ROCKY")
		if m.getClimate() == iRocky:
			for key in terrain_profiles.keys():
				h_dens, p_dens = terrain_profiles[key]
				new_h = int(h_dens * 1.2)
				new_p = int(p_dens * 1.1)
				if new_h > 100: new_h = 100
				if new_p > 100: new_p = 100
				terrain_profiles[key] = (new_h, new_p)

		for data in region_data:
			name, r_type_raw, cx, cy, d1, d2, d3, terrain, grain, h_grain, water_prc, bReduceEdges = data
			r_type = r_type_raw.upper()
			
			# 1. Coordinate Math
			center_x = cx * self.iW
			center_y = cy * self.iH
			radius_x = (d1 / 2.0) * self.iW
			radius_y = (d2 / 2.0) * self.iH
			height_tiles = d2 * self.iH
			max_radius_tiles = math.sqrt(radius_x**2 + radius_y**2)
			
			iWest = max(0, int(center_x - max_radius_tiles))
			iEast = min(self.iW - 1, int(center_x + max_radius_tiles))
			iSouth = max(0, int(center_y - max_radius_tiles))
			iNorth = min(self.iH - 1, int(center_y + max_radius_tiles))
			
			reg_w, reg_h = iEast - iWest + 1, iNorth - iSouth + 1
			if reg_w <= 0 or reg_h <= 0: continue

			# 2. Fractal Initialization
			NiTextOut("Generating %s (Geometric Fractal) ..." % name)
			
			# This fractal is now shared by BOTH Land and Water regions
			regionContFrac = CyFractal()
			regionContFrac.fracInit(reg_w, reg_h, grain, self.dice, 0, -1, -1)
			
			# Calculate threshold for the "Active" part of the fractal
			if water_prc <= 0:
				iWaterThreshold = -1
			elif water_prc >= 100:
				iWaterThreshold = 255
			else:
				iWaterThreshold = regionContFrac.getHeightFromPercent(water_prc + sea)

			is_subtractive = (terrain == "water")
			bUseReducedEdges = False
			if bReduceEdges and water_prc > 0:
				if is_subtractive or water_prc < 100:
					bUseReducedEdges = True
			iWaterThresholds = []
			if bUseReducedEdges:
				for iPercent in range(101):
					iWaterThresholds.append(regionContFrac.getHeightFromPercent(iPercent))
			
			# Only Land regions need Hill/Peak fractals
			if not is_subtractive:
				regionHillsFrac = CyFractal()
				regionPeaksFrac = CyFractal()
				regionHillsFrac.fracInit(reg_w, reg_h, h_grain, self.dice, 0, -1, -1)
				regionPeaksFrac.fracInit(reg_w, reg_h, h_grain+1, self.dice, 0, -1, -1)

				h_dens, p_dens = terrain_profiles.get(terrain, terrain_profiles["default"])
				iHillThreshold = regionHillsFrac.getHeightFromPercent(100 - h_dens)
				iPeakThreshold = regionPeaksFrac.getHeightFromPercent(100 - p_dens)

			# Rotation/Geometry Math
			rad = -math.radians(d3)
			cosA, sinA = math.cos(rad), math.sin(rad)
			v_dist, b_dist = (2.0 / 3.0) * height_tiles, (1.0 / 3.0) * height_tiles
			invRxSq, invRySq = 0.0, 0.0
			if radius_x > 0: invRxSq = 1.0 / (radius_x * radius_x)
			if radius_y > 0: invRySq = 1.0 / (radius_y * radius_y)

			# 3. Iterate over the grid
			for x in range(reg_w):
				world_x = x + iWest
				# Add 0.5 to world_x to get the center of the tile
				dx = (float(world_x) + 0.5) - center_x
				for y in range(reg_h):
					world_y = y + iSouth
					# Add 0.5 to world_y to get the center of the tile
					dy = (float(world_y) + 0.5) - center_y

					# Now, tiles on either side of an even-numbered split will have 
					# identical distance values (e.g., -0.5 and 0.5).
					# Geometry Check
					rx = dx * cosA - dy * sinA
					ry = dx * sinA + dy * cosA
					is_inside = False
					max_rx = 0.0
					if r_type == "ELLIPSE":
						if (rx*rx * invRxSq) + (ry*ry * invRySq) <= 1.0: is_inside = True
					elif r_type == "ISOTRI":
						if ry >= -b_dist and ry <= v_dist:
							max_rx = radius_x * (v_dist - ry) / height_tiles
							if abs(rx) <= max_rx: is_inside = True
					else: # RECT
						if abs(rx) <= radius_x and abs(ry) <= radius_y: is_inside = True

					if not is_inside: continue
						
					# Decide plot type
					world_i = world_y * self.iW + world_x
					val = regionContFrac.getHeight(x, y)
					iLocalWaterThreshold = iWaterThreshold
					if bUseReducedEdges:
						iLocalWaterThreshold = self.getReducedEdgeWaterThreshold(
							r_type, water_prc, iWaterThreshold, iWaterThresholds,
							rx, ry, invRxSq, invRySq, radius_x, radius_y,
							height_tiles, b_dist, v_dist, max_rx, is_subtractive)
					
					if is_subtractive:
						# WATER REGION: If fractal roll is within the water percent, punch a hole.
						# Setting water_prc=100 will now correctly turn every tile to ocean.
						if val <= iLocalWaterThreshold:
							self.wholeworldPlotTypes[world_i] = PlotTypes.PLOT_OCEAN
					else:
						# LAND REGION: Skip tiles within the water percent threshold (remains ocean).
						if val <= iLocalWaterThreshold: 
							continue
						
						# Process Hills and Peaks for land
						if regionHillsFrac.getHeight(x, y) >= iHillThreshold:
							if regionPeaksFrac.getHeight(x, y) >= iPeakThreshold:
								self.wholeworldPlotTypes[world_i] = PlotTypes.PLOT_PEAK
							else:
								self.wholeworldPlotTypes[world_i] = PlotTypes.PLOT_HILLS
						else:
							self.wholeworldPlotTypes[world_i] = PlotTypes.PLOT_LAND
							
		return self.wholeworldPlotTypes

def generatePlotTypes():
	"""Specify map regions here."""
	NiTextOut("Setting Plot Types (Python Central Plains) ...")
	
	global _START_PLOT_MAP, _DEBUG_REGIONS
	_START_PLOT_MAP = None

	gc = CyGlobalContext()
	m = CyMap()
	climate = m.getClimate()
	
	peak_opt = 0
	geography_opt = m.getCustomMapOption(2)
	bridge_opt = m.getCustomMapOption(3)
	iRawSeaLevelChange = gc.getSeaLevelInfo(m.getSeaLevel()).getSeaLevelChange()
	fSeaSizeChange = 0.0
	iWaterPercentChange = 0
	if iRawSeaLevelChange > 0:
		fSeaSizeChange = 0.1
		iWaterPercentChange = -10
	elif iRawSeaLevelChange < 0:
		fSeaSizeChange = -0.2
	
	regions = []
	base_regions = []
	additional_regions = []
	bridge_regions = []
	
	sizekey = m.getWorldSize()
	sizevalues = {
		WorldSizeTypes.WORLDSIZE_DUEL:		(3,2,1),
		WorldSizeTypes.WORLDSIZE_TINY:		(3,2,1),
		WorldSizeTypes.WORLDSIZE_SMALL:		(4,2,1),
		WorldSizeTypes.WORLDSIZE_STANDARD:	(4,2,1),
		WorldSizeTypes.WORLDSIZE_LARGE:		(5,2,1),
		WorldSizeTypes.WORLDSIZE_HUGE:		(5,2,1)
	}
	(ScatterGrain, BalanceGrain, GatherGrain) = sizevalues[sizekey]
	ZeroGrain = 0

	# Name, Type, CX, CY, W, H, Angle, Terrain, Grain, Hills, Water%, bReduceEdges
	regions = []
	if geography_opt == 0: # Water Ring
		bEnforceLandEdge = 1
		# Name, Type, CX, CY, W, H, Angle, Terrain, Grain, Hills, Water%, bReduceEdges
		base_regions = [
			("BG", "Rect", 0.500, 0.500, 1.000, 1.000, 0, "default", GatherGrain, ScatterGrain, 0, False),
			("Sea", "Ellipse", 0.500, 0.500, 0.8 + fSeaSizeChange, 0.85 + fSeaSizeChange, 0, "water", ScatterGrain, ScatterGrain, 90, True),
		]
		additional_regions = [
			("Hill Ring", "Ellipse", 0.500, 0.500, 0.45, 0.45, 0, "plateau", ScatterGrain, ScatterGrain, 5, False),
			("Basin", "Ellipse", 0.500, 0.500, 0.350, 0.350, 0, "flat", GatherGrain, ScatterGrain, 10, False),
			("Core", "Ellipse", 0.500, 0.500, 0.150, 0.150, 0, "highland", GatherGrain, ScatterGrain, 0, False),
		]

	else: # Mountain Ring
		bEnforceLandEdge = 0
		base_regions = [
			("BG", "Ellipse", 0.500, 0.500, 1.1 - fSeaSizeChange*1.5, 1.05 - fSeaSizeChange*1.5, 0, "default", BalanceGrain, ScatterGrain, 7, True),
			("Mountain Ring", "Ellipse", 0.50, 0.500, 0.45, 0.5, 0, "alpine", ScatterGrain, ScatterGrain, 0, True),
		]
		additional_regions = [
			# ("Hill Ring", "Ellipse", 0.500, 0.500, 0.30, 0.35, 0, "plateau", ScatterGrain, ScatterGrain, 5, False),
			("Basin", "Ellipse", 0.500, 0.500, 0.3, 0.35, 0, "flat", GatherGrain, ScatterGrain, 0, False),
			("Core", "Ellipse", 0.500, 0.500, 0.150, 0.150, 0, "highland", GatherGrain, ScatterGrain, 0, False),
		]

	if bridge_opt == 1: # Land Bridge
		# Name, Type, CX, CY, W, H, Angle, Terrain, Grain, Hills, Water%, bReduceEdges
		bridge_regions = [
			("bridge1", "Rect", 0.500, 0.500, 0.7, 0.05, 60, "default", GatherGrain, ScatterGrain, 0, False),
			("bridge2", "Rect", 0.500, 0.500, 0.7, 0.05, -60, "default", GatherGrain, ScatterGrain, 0, False),
			("bridge3", "Rect", 0.500, 0.500, 0.900, 0.05, 0, "default", GatherGrain, ScatterGrain, 0, False),
		]
	elif bridge_opt == 2: # Sunken Land Bridge
		# Name, Type, CX, CY, W, H, Angle, Terrain, Grain, Hills, Water%, bReduceEdges
		bridge_regions = [
			("bridge1", "Rect", 0.500, 0.500, 0.7, 0.1, 60, "default", ScatterGrain, ScatterGrain, 50, False),
			("bridge2", "Rect", 0.500, 0.500, 0.7, 0.1, -60, "default", ScatterGrain, ScatterGrain, 50, False),
			("bridge3", "Rect", 0.500, 0.500, 0.900, 0.05, 0, "default", ScatterGrain, ScatterGrain, 50, False),
		]

	
	regions.extend(base_regions)
	regions.extend(bridge_regions)
	regions.extend(additional_regions)

	# Peak Reduction Logic
	processed_regions = []
	for r in regions:
		r_list = list(r)
		terrain = r_list[7]
		if peak_opt == 0: # Flatten Alpine
			if terrain == "alpine": r_list[7] = "highland"
		elif peak_opt == 1: # Flatten Highland
			if terrain == "highland": r_list[7] = "plateau"
			if terrain == "alpine": r_list[7] = "highland"
		processed_regions.append(tuple(r_list))

	# Store the list for the debug sign placer
	_DEBUG_REGIONS = regions

	global plotgen
	plotgen = GeometricMultiFractal()
	plotTypes = plotgen.generatePlotsByRegion(regions)
	
	# ENFORCE LAND EDGES
	if bEnforceLandEdge == 1:
		# We iterate through the final plot array and force edges to PLOT_LAND
		iW = m.getGridWidth()
		iH = m.getGridHeight()
		iCornerW = iW / 4
		iCornerH = iH / 4
		for x in range(iW):
			for y in range(iH):
				if x == 0 or x == iW - 1 or y == 0 or y == iH - 1:
					bSkipCorner = False
					if y == 0 or y == iH - 1:
						if x < iCornerW or x >= iW - iCornerW:
							bSkipCorner = True
					if x == 0 or x == iW - 1:
						if y < iCornerH or y >= iH - iCornerH:
							bSkipCorner = True
					if bSkipCorner:
						continue

					i = y * iW + x
					# If it's water or a peak, force it to be flat or hill
					if plotTypes[i] == PlotTypes.PLOT_OCEAN:
						plotTypes[i] = PlotTypes.PLOT_LAND
					if plotTypes[i] == PlotTypes.PLOT_PEAK:
						plotTypes[i] = PlotTypes.PLOT_HILLS

	
	return plotTypes

########################################
# Terrain & Feature Generation
########################################
def calculateInternalLat(iX, iY):
	"Return radial distance from map center, normalized to 0.0 at center and 1.0 at the far edge."
	map = CyMap()
	iW = map.getGridWidth()
	iH = map.getGridHeight()
	
	# Avoid division by zero
	if iW <= 1: iW = 2
	if iH <= 1: iH = 2
	
	center_x = iW / 2.0
	center_y = iH / 2.0
	dx = (float(iX) + 0.5) - center_x
	dy = (float(iY) + 0.5) - center_y
	fDist = math.sqrt((dx * dx) + (dy * dy))
	fMaxDist = math.sqrt((center_x * center_x) + (center_y * center_y))
	if fMaxDist <= 0.0:
		return 0.0
	resLat = fDist / fMaxDist
	
	if resLat > 1.0: resLat = 1.0
	if resLat < 0.0: resLat = 0.0
	return resLat

CLIMATE_JUNGLE_TUNDRA_JUNGLE = [-0.05, 0.7, -0.2]
CLIMATE_TUNDRA_JUNGLE_TUNDRA = [0.7, 0.0, 1.0]

def interpolateClimateLatitude(rawLat, climatePoints):
	if rawLat <= 0.5:
		fSegment = rawLat / 0.5
		lat = climatePoints[0] + ((climatePoints[1] - climatePoints[0]) * fSegment)
	else:
		fSegment = (rawLat - 0.5) / 0.5
		lat = climatePoints[1] + ((climatePoints[2] - climatePoints[1]) * fSegment)
	if lat > 1.0: lat = 1.0
	if lat < 0.0: lat = 0.0
	return lat

def getClimatePatternLatitude(rawLat):
	map = CyMap()
	if map.getCustomMapOption(0) == 0:
		return interpolateClimateLatitude(rawLat, CLIMATE_JUNGLE_TUNDRA_JUNGLE)
	return interpolateClimateLatitude(rawLat, CLIMATE_TUNDRA_JUNGLE_TUNDRA)

def getClimateNoise(iX, iY):
	"Return deterministic coherent plot noise from about -1.0 to 1.0."
	map = CyMap()
	iW = map.getGridWidth()
	iH = map.getGridHeight()
	if iW <= 1: iW = 2
	if iH <= 1: iH = 2

	fX = float(iX) / (iW - 1)
	fY = float(iY) / (iH - 1)
	fTurn = 6.283185307

	fValue = math.sin((fX * 4.0 + fY * 1.5) * fTurn)
	fValue += math.sin((fX * 9.0 - fY * 5.0 + 0.37) * fTurn) * 0.50
	fValue += math.cos((fX * 15.0 + fY * 11.0 + 0.19) * fTurn) * 0.25

	return fValue / 1.75

def applyNaturalClimateDetails(iX, iY, lat, rawLat):
	"Break up tropical and polar bands while preserving the selected radial climate pattern."
	edgeWeight = abs((rawLat * 2.0) - 1.0)
	edgeWeight = edgeWeight * edgeWeight
	detail = 0.006 + (0.035 * edgeWeight)

	lat = lat + (getClimateNoise(iX, iY) * detail)

	if lat > 1.0: lat = 1.0
	if lat < 0.0: lat = 0.0
	return lat

# subclass TerrainGenerator to eliminate arctic, equatorial latitudes
class ISTerrainGenerator(CvMapGeneratorUtil.TerrainGenerator):
	def getLatitudeAtPlot(self, iX, iY):
		rawLat = calculateInternalLat(iX, iY)
		lat = getClimatePatternLatitude(rawLat)
		lat = applyNaturalClimateDetails(iX, iY, lat, rawLat)
		return lat

def generateTerrainTypes():
	NiTextOut("Generating Terrain (Python Inland Sea) ...")
	terraingen = ISTerrainGenerator()
	terrainTypes = terraingen.generateTerrain()
	return terrainTypes

# subclass FeatureGenerator to eliminate arctic, equatorial latitudes
class ISFeatureGenerator(CvMapGeneratorUtil.FeatureGenerator):
	def getLatitudeAtPlot(self, iX, iY):
		rawLat = calculateInternalLat(iX, iY)
		lat = getClimatePatternLatitude(rawLat)
		lat = applyNaturalClimateDetails(iX, iY, lat, rawLat)
		return lat

	def getForestVarietyAtPlot(self, iX, iY):
		lat = self.getLatitudeAtPlot(iX, iY)
		if lat < 0.40:
			return 0
		if lat >= 0.55:
			return 2
		return 1

	def addForestsAtPlot(self, pPlot, iX, iY, lat):
		if pPlot.canHaveFeature(self.featureForest):
			if self.forests.getHeight(iX, iY) >= self.iForestLevel:
				pPlot.setFeatureType(self.featureForest, self.getForestVarietyAtPlot(iX, iY))

def addFeatures():
	NiTextOut("Adding Features (Python Inland Sea) ...")
	featuregen = ISFeatureGenerator()
	featuregen.addFeatures()
	return 0

def _get_river_center_delta(iX, iY, iW, iH):
	center_x = iW / 2.0
	center_y = iH / 2.0
	dx = (float(iX) + 0.5) - center_x
	dy = (float(iY) + 0.5) - center_y
	return (dx, dy)

def _get_river_noise(iX, iY, iSalt):
	iValue = (iX * 374761393) + (iY * 668265263) + (iSalt * 1442695041)
	iValue = (iValue ^ (iValue / 13)) * 1274126177
	iValue = iValue ^ (iValue / 16)
	if iValue < 0:
		iValue = -iValue
	return (iValue % 201) - 100

def _get_river_outward_direction(iX, iY, iW, iH):
	(dx, dy) = _get_river_center_delta(iX, iY, iW, iH)
	ax = abs(dx)
	ay = abs(dy)
	if abs(ax - ay) <= 2.0:
		if _get_river_noise(iX, iY, 1) >= 0:
			ax += 3.0
		else:
			ay += 3.0
	if ax >= ay:
		if dx < 0:
			return CardinalDirectionTypes.CARDINALDIRECTION_WEST
		return CardinalDirectionTypes.CARDINALDIRECTION_EAST
	if dy < 0:
		return CardinalDirectionTypes.CARDINALDIRECTION_SOUTH
	return CardinalDirectionTypes.CARDINALDIRECTION_NORTH

def _get_river_inward_direction(iX, iY, iW, iH):
	(dx, dy) = _get_river_center_delta(iX, iY, iW, iH)
	ax = abs(dx)
	ay = abs(dy)
	if abs(ax - ay) <= 2.0:
		if _get_river_noise(iX, iY, 2) >= 0:
			ax += 3.0
		else:
			ay += 3.0
	if ax >= ay:
		if dx < 0:
			return CardinalDirectionTypes.CARDINALDIRECTION_EAST
		return CardinalDirectionTypes.CARDINALDIRECTION_WEST
	if dy < 0:
		return CardinalDirectionTypes.CARDINALDIRECTION_NORTH
	return CardinalDirectionTypes.CARDINALDIRECTION_SOUTH

def _get_water_ring_river_distance(iX, iY, iW, iH):
	fRingWidth = 0.6
	fRingHeight = 0.65
	radius_x = (fRingWidth / 2.0) * iW
	radius_y = (fRingHeight / 2.0) * iH
	if radius_x <= 0.0 or radius_y <= 0.0:
		return 0.0
	(dx, dy) = _get_river_center_delta(iX, iY, iW, iH)
	return math.sqrt(((dx * dx) / (radius_x * radius_x)) + ((dy * dy) / (radius_y * radius_y)))

class KotHPathNavigator:
	def __init__(self, map_obj, dice):
		self.map = map_obj
		self.dice = dice
		self.iW = map_obj.getGridWidth()
		self.iH = map_obj.getGridHeight()
		self.noise = CyFractal()
		self.noise.fracInit(self.iW, self.iH, 2, self.dice, 0, -1, -1)

	def is_any_water(self, x, y):
		if x < 0 or x >= self.iW or y < 0 or y >= self.iH: return False
		return self.map.plot(x, y).isWater()

	def get_best_move(self, cx, cy, tx, ty, visited, meander):
		best_score = 999999.0
		best_move = None
		moves = [(1,0), (-1,0), (0,1), (0,-1), (1,1), (1,-1), (-1,1), (-1,-1)]

		for move in moves:
			nx = cx + move[0]
			ny = cy + move[1]
			if nx < 0 or nx >= self.iW or ny < 0 or ny >= self.iH: continue

			bVisited = False
			for v in visited:
				if nx == v[0] and ny == v[1]:
					bVisited = True
					break
			if bVisited: continue

			dist = math.sqrt((nx - tx)**2 + (ny - ty)**2)
			n_val = (self.noise.getHeight(nx, ny) / 100.0) - 0.5
			score = dist * (1.0 + (n_val * meander))

			if score < best_score:
				best_score = score
				best_move = (nx, ny, move[0], move[1])

		return best_move

	def generate_path(self, start, end, meander):
		curr_x, curr_y = start
		path = [(curr_x, curr_y)]
		visited = [(curr_x, curr_y)]

		max_steps = (abs(curr_x - end[0]) + abs(curr_y - end[1])) * 4
		if max_steps < 8:
			max_steps = 8
		for i in range(max_steps):
			if curr_x == end[0] and curr_y == end[1]: break
			move = self.get_best_move(curr_x, curr_y, end[0], end[1], visited, meander)
			if not move: break
			curr_x = move[0]
			curr_y = move[1]
			path.append((curr_x, curr_y))
			visited.append((curr_x, curr_y))

			if i > 0:
				if self.is_any_water(curr_x, curr_y):
					break

		return path

class KotHStandardRiverMaker:
	def __init__(self, navigator):
		self.nav = navigator
		self.map = navigator.map

	def build(self, checkpoints, meander):
		riverID = self.map.getNextRiverID()
		self.map.incrementNextRiverID()
		for i in range(len(checkpoints) - 1):
			start = (int(self.nav.iW * checkpoints[i][0]), int(self.nav.iH * checkpoints[i][1]))
			end = (int(self.nav.iW * checkpoints[i+1][0]), int(self.nav.iH * checkpoints[i+1][1]))
			path = self.nav.generate_path(start, end, meander)
			if not path: break

			for j in range(len(path)-1):
				curr = path[j]
				nextPlot = path[j+1]
				dx = nextPlot[0] - curr[0]
				dy = nextPlot[1] - curr[1]
				bStop = self._apply_river_flags(curr[0], curr[1], dx, dy, riverID)
				if bStop: return

	def _apply_river_flags(self, x, y, dx, dy, rID):
		N = CardinalDirectionTypes.CARDINALDIRECTION_NORTH
		S = CardinalDirectionTypes.CARDINALDIRECTION_SOUTH
		E = CardinalDirectionTypes.CARDINALDIRECTION_EAST
		W = CardinalDirectionTypes.CARDINALDIRECTION_WEST
		bStop = False

		if dx != 0:
			if dx == 1:
				tx = x
				flow = E
				look_x = tx + 1
			else:
				tx = x - 1
				flow = W
				look_x = tx - 1

			if self.nav.is_any_water(look_x, y) or self.nav.is_any_water(look_x, y-1):
				bStop = True

			p = self.map.plot(tx, y)
			if p:
				if not self.nav.is_any_water(tx, y):
					if not self.nav.is_any_water(tx, y-1):
						if self._check_merge(tx, y, False, flow):
							bStop = True
						p.setNOfRiver(True, flow)
						p.setRiverID(rID)
			if bStop: return True

		if dy != 0:
			tx = x + dx - 1
			if dy == 1:
				ty = y
				flow = N
				look_y = ty + 1
			else:
				ty = y - 1
				flow = S
				look_y = ty - 1

			if self.nav.is_any_water(tx, look_y) or self.nav.is_any_water(tx+1, look_y):
				bStop = True

			p = self.map.plot(tx, ty)
			if p:
				if not self.nav.is_any_water(tx, ty):
					if not self.nav.is_any_water(tx+1, ty):
						if self._check_merge(tx, ty, True, flow):
							bStop = True
						p.setWOfRiver(True, flow)
						p.setRiverID(rID)

		return bStop

	def _check_merge(self, x, y, is_vertical, flow):
		N = CardinalDirectionTypes.CARDINALDIRECTION_NORTH
		S = CardinalDirectionTypes.CARDINALDIRECTION_SOUTH
		E = CardinalDirectionTypes.CARDINALDIRECTION_EAST
		W = CardinalDirectionTypes.CARDINALDIRECTION_WEST
		if is_vertical:
			if flow == N:
				p = self.map.plot(x, y+1)
				if p and ((p.isWOfRiver() and p.getRiverNSDirection() == N) or (p.isNOfRiver() and p.getRiverWEDirection() == W)): return True
				p = self.map.plot(x+1, y+1)
				if p and (p.isNOfRiver() and p.getRiverWEDirection() == E): return True
			else:
				p = self.map.plot(x, y)
				if p and (p.isNOfRiver() and p.getRiverWEDirection() == W): return True
				p = self.map.plot(x, y-1)
				if p and (p.isWOfRiver() and p.getRiverNSDirection() == S): return True
				p = self.map.plot(x+1, y)
				if p and (p.isNOfRiver() and p.getRiverWEDirection() == E): return True
		else:
			if flow == E:
				p = self.map.plot(x, y)
				if p and (p.isWOfRiver() and p.getRiverNSDirection() == N): return True
				p = self.map.plot(x, y-1)
				if p and (p.isWOfRiver() and p.getRiverNSDirection() == S): return True
				p = self.map.plot(x+1, y)
				if p and (p.isNOfRiver() and p.getRiverWEDirection() == E): return True
			else:
				p = self.map.plot(x-1, y)
				if p and ((p.isNOfRiver() and p.getRiverWEDirection() == W) or (p.isWOfRiver() and p.getRiverNSDirection() == N)): return True
				p = self.map.plot(x-1, y-1)
				if p and (p.isWOfRiver() and p.getRiverNSDirection() == S): return True
		return False

class KotH_ExtraRivers:
	def __init__(self, map_obj, gc, dice):
		self.map = map_obj
		self.gc = gc
		self.dice = dice
		self.engine = CyEngine()
		self.iW = map_obj.getGridWidth()
		self.iH = map_obj.getGridHeight()
		self.bDebugSignsEnabled = (map_obj.getCustomMapOption(6) == 1)

	def addRiverDebugSign(self, pPlot, msg):
		if not self.bDebugSignsEnabled: return
		if pPlot is None: return
		if pPlot.isNone(): return
		self.engine.addSign(pPlot, -1, msg)

	def getExtraRiverCount(self):
		sizekey = self.map.getWorldSize()
		sizevalues = {
			WorldSizeTypes.WORLDSIZE_DUEL: 4,
			WorldSizeTypes.WORLDSIZE_TINY: 5,
			WorldSizeTypes.WORLDSIZE_SMALL: 6,
			WorldSizeTypes.WORLDSIZE_STANDARD: 7,
			WorldSizeTypes.WORLDSIZE_LARGE: 8,
			WorldSizeTypes.WORLDSIZE_HUGE: 9
		}
		return sizevalues.get(sizekey, 4)

	def hasAdjacentRiver(self, pPlot):
		startX = pPlot.getX()
		startY = pPlot.getY()

		for dx in range(-1, 2):
			for dy in range(-1, 2):
				x = startX + dx
				y = startY + dy
				if x < 0 or x >= self.iW: continue
				if y < 0 or y >= self.iH: continue
				pAdj = self.map.plot(x, y)
				if pAdj.isNOfRiver() or pAdj.isWOfRiver():
					return True

		return False

	def removeNearbyRiverStarts(self, candidates, pStart, iMinDistance):
		filtered = []
		startX = pStart.getX()
		startY = pStart.getY()

		for pPlot in candidates:
			if plotDistance(startX, startY, pPlot.getX(), pPlot.getY()) >= iMinDistance:
				filtered.append(pPlot)

		return filtered

	def removeAdjacentRiverStarts(self, candidates):
		filtered = []

		for pPlot in candidates:
			if not self.hasAdjacentRiver(pPlot):
				filtered.append(pPlot)

		return filtered

	def getCandidateScore(self, pPlot):
		score = 0
		if pPlot.isHills():
			score += 100
		score += int((1.0 - _get_water_ring_river_distance(pPlot.getX(), pPlot.getY(), self.iW, self.iH)) * 50.0)
		return score

	def isInSourceCore(self, x, y):
		return _plot_in_ellipse(x, y, 0.500, 0.500, 0.25, 0.25, self.iW, self.iH)

	def collectCandidates(self):
		candidates = []
		for x in range(self.iW):
			for y in range(self.iH):
				if not self.isInSourceCore(x, y): continue
				pPlot = self.map.plot(x, y)
				if pPlot.isNone(): continue
				if pPlot.isWater(): continue
				if pPlot.isPeak(): continue
				if self.hasAdjacentRiver(pPlot): continue
				candidates.append(pPlot)
		return candidates

	def chooseCandidate(self, candidates):
		bestScore = -1
		bestCandidates = []
		for pPlot in candidates:
			score = self.getCandidateScore(pPlot)
			if score > bestScore:
				bestScore = score
				bestCandidates = [pPlot]
			elif score == bestScore:
				bestCandidates.append(pPlot)
		if len(bestCandidates) == 0:
			return None
		return bestCandidates[self.dice.get(len(bestCandidates), "KotH Extra River Start")]

	def getExtraRiverEndpoint(self, startX, startY):
		(dx, dy) = _get_river_center_delta(startX, startY, self.iW, self.iH)
		ax = abs(dx)
		ay = abs(dy)
		if abs(ax - ay) <= 2.0:
			if _get_river_noise(startX, startY, 5) >= 0:
				ax += 3.0
			else:
				ay += 3.0

		centerX = self.iW / 2.0
		centerY = self.iH / 2.0
		geography_opt = self.map.getCustomMapOption(2)
		endX = startX
		endY = startY
		if ax >= ay:
			if dx < 0:
				if geography_opt == 1:
					endX = 0
				else:
					endX = int(centerX - (0.35 * self.iW))
			else:
				if geography_opt == 1:
					endX = self.iW - 1
				else:
					endX = int(centerX + (0.35 * self.iW))
		else:
			if dy < 0:
				if geography_opt == 1:
					endY = 0
				else:
					endY = int(centerY - (0.38 * self.iH))
			else:
				if geography_opt == 1:
					endY = self.iH - 1
				else:
					endY = int(centerY + (0.38 * self.iH))

		if endX < 0: endX = 0
		if endX >= self.iW: endX = self.iW - 1
		if endY < 0: endY = 0
		if endY >= self.iH: endY = self.iH - 1
		return (endX, endY)

	def addExtraRivers(self):
		self.map.recalculateAreas()
		nav = KotHPathNavigator(self.map, self.dice)
		rivers = KotHStandardRiverMaker(nav)
		candidates = self.collectCandidates()
		if len(candidates) == 0:
			print "KotH extra rivers skipped: no center candidates"
			return

		iExtraRivers = self.getExtraRiverCount()
		for iRiver in range(iExtraRivers):
			if len(candidates) == 0:
				print "KotH extra river skipped: candidates exhausted"
				break

			pStart = self.chooseCandidate(candidates)
			if pStart is None:
				print "KotH extra river skipped: no chosen candidate"
				break
			candidates = self.removeNearbyRiverStarts(candidates, pStart, 3)
			startX = pStart.getX()
			startY = pStart.getY()
			endX, endY = self.getExtraRiverEndpoint(startX, startY)

			startRelX = float(startX) / float(self.iW)
			startRelY = float(startY) / float(self.iH)
			endRelX = float(endX) / float(self.iW)
			endRelY = float(endY) / float(self.iH)
			rivers.build([(startRelX, startRelY), (endRelX, endRelY)], meander=0.25)
			candidates = self.removeAdjacentRiverStarts(candidates)
			self.addRiverDebugSign(pStart, "KotH river %d" % (iRiver + 1))
			print "KotH extra river %d from (%d, %d) toward (%d, %d)" % (iRiver + 1, startX, startY, endX, endY)

def KotHAddExtraRivers():
	map = CyMap()
	gc = CyGlobalContext()
	dice = gc.getGame().getMapRand()
	extraRivers = KotH_ExtraRivers(map, gc, dice)
	extraRivers.addExtraRivers()

def addRivers():
	KotHAddExtraRivers()
	CyPythonMgr().allowDefaultImpl()

def getRiverStartCardinalDirection(argsList):
	pPlot = argsList[0]
	map = CyMap()
	
	iX = pPlot.getX()
	iY = pPlot.getY()
	iW = map.getGridWidth()
	iH = map.getGridHeight()
	geography_opt = map.getCustomMapOption(2)
	
	if geography_opt == 0:
		if _get_water_ring_river_distance(iX, iY, iW, iH) <= 1.0:
			return _get_river_outward_direction(iX, iY, iW, iH)
		return _get_river_inward_direction(iX, iY, iW, iH)

	return _get_river_outward_direction(iX, iY, iW, iH)

def getRiverAltitude(argsList):
	pPlot = argsList[0]
	map = CyMap()

	iX = pPlot.getX()
	iY = pPlot.getY()
	iW = map.getGridWidth()
	iH = map.getGridHeight()
	geography_opt = map.getCustomMapOption(2)
	
	if geography_opt == 0:
		fDist = _get_water_ring_river_distance(iX, iY, iW, iH)
		iNoise = _get_river_noise(iX, iY, 3)
		iNoiseStrength = int(abs(fDist - 1.0) * 100.0)
		if iNoiseStrength > 50:
			iNoiseStrength = 50
		if fDist <= 1.0:
			return int((1.0 - fDist) * 1000.0) + ((iNoise * iNoiseStrength) / 100)
		return int((fDist - 1.0) * 1000.0) + ((iNoise * iNoiseStrength) / 100)

	(dx, dy) = _get_river_center_delta(iX, iY, iW, iH)
	fMaxDist = math.sqrt(((iW / 2.0) * (iW / 2.0)) + ((iH / 2.0) * (iH / 2.0)))
	if fMaxDist <= 0.0:
		return 0
	fDist = math.sqrt((dx * dx) + (dy * dy))
	iNoise = _get_river_noise(iX, iY, 4)
	return int((1.0 - (fDist / fMaxDist)) * 1000.0) + ((iNoise * 90) / 100)

# -----------------------------------------------------------------------------
# Normalization overrides
# -----------------------------------------------------------------------------

########################################
# Custom Resource Options
########################################
class ResourceManager:
	# Core utilities
	def __init__(self, map_obj, gc, dice):
		"Store map context and read debug sign option."
		self.map = map_obj
		self.gc = gc
		self.dice = dice
		self.engine = CyEngine()
		self.iW = map_obj.getGridWidth()
		self.iH = map_obj.getGridHeight()
		self.bDebugSignsEnabled = (map_obj.getCustomMapOption(6) == 1)

	def _bonus_id(self, name):
		"Return the XML info id for a bonus name."
		return self.gc.getInfoTypeForString(name)

	def _bonus_name_from_id(self, iBonus):
		"Return the XML bonus name for an info id."
		return self.gc.getBonusInfo(iBonus).getType()

	def _debug_sign(self, pPlot, msg):
		"Add a map sign when debug signs are enabled."
		if not self.bDebugSignsEnabled: return
		if pPlot is None: return
		if pPlot.isNone(): return
		self.engine.addSign(pPlot, -1, msg)

	def _shuffle_list(self, source_list, log_label):
		"Return a shuffled copy using the map random stream."
		shuffled = []
		for item in source_list:
			shuffled.append(item)

		for i in range(len(shuffled)):
			j = self.dice.get(len(shuffled), log_label)
			temp = shuffled[i]
			shuffled[i] = shuffled[j]
			shuffled[j] = temp

		return shuffled

	def _bonus_ids_from_names(self, bonusNames):
		"Convert bonus XML names to info ids."
		bonusIDs = []
		for bonusName in bonusNames:
			bonusIDs.append(self._bonus_id(bonusName))
		return bonusIDs

	def swap_resources(self, target_name, replace_name):
		"""Globally replaces target with replace, or removes if None."""
		iTarget = self._bonus_id(target_name)
		iReplace = -1
		if replace_name is not None:
			iReplace = self._bonus_id(replace_name)

		for i in range(self.map.numPlots()):
			pPlot = self.map.plotByIndex(i)
			if pPlot.getBonusType(-1) == iTarget:
				pPlot.setBonusType(iReplace)

	# Player and start plot helpers
	def _get_player_count_for_team(self, iTeam):
		"Return the number of living players on a team."
		iCount = 0
		for iPlayer in range(self.gc.getMAX_CIV_PLAYERS()):
			pPlayer = self.gc.getPlayer(iPlayer)
			if pPlayer.isEverAlive() and pPlayer.getTeam() == iTeam:
				iCount += 1
		return iCount

	def _get_team_region_plots(self, iTeam):
		"Return all plots in a team assigned region."
		global teamHalfMap, northThreshold, southThreshold

		plots = []
		if not teamHalfMap.has_key(iTeam):
			return plots

		region = teamHalfMap[iTeam]
		iWest = 0
		iEast = self.iW
		iSouth = 0
		iNorth = self.iH

		if region == 0:
			iSouth = northThreshold
		elif region == 1:
			iNorth = southThreshold
		elif region == 2:
			iEast = int(self.iW * 0.3)
		elif region == 3:
			iWest = int(self.iW * 0.7)
		elif region == 10:
			iEast = int(self.iW * 0.3)
			iNorth = int(self.iH * 0.3)
		elif region == 11:
			iWest = int(self.iW * 0.7)
			iNorth = int(self.iH * 0.3)
		elif region == 12:
			iEast = int(self.iW * 0.3)
			iSouth = int(self.iH * 0.7)
		elif region == 13:
			iWest = int(self.iW * 0.7)
			iSouth = int(self.iH * 0.7)

		for x in range(iWest, iEast):
			for y in range(iSouth, iNorth):
				pPlot = self.map.plot(x, y)
				if pPlot.isNone(): continue
				if not _plot_in_team_start_region(pPlot, region, self.iW, self.iH): continue
				plots.append(pPlot)

		return plots

	def _plot_in_team_region(self, pPlot, iTeam):
		"Return true when a plot is inside a team assigned region."
		global teamHalfMap, northThreshold, southThreshold

		if not teamHalfMap.has_key(iTeam):
			return False

		region = teamHalfMap[iTeam]
		x = pPlot.getX()
		y = pPlot.getY()

		if _is_ellipse_team_region(region):
			return _plot_in_team_start_region(pPlot, region, self.iW, self.iH)
		elif region == 0:
			return y >= northThreshold
		elif region == 1:
			return y < southThreshold
		elif region == 2:
			return x < int(self.iW * 0.3)
		elif region == 3:
			return x >= int(self.iW * 0.7)
		elif region == 10:
			return x < int(self.iW * 0.3) and y < int(self.iH * 0.3)
		elif region == 11:
			return x >= int(self.iW * 0.7) and y < int(self.iH * 0.3)
		elif region == 12:
			return x < int(self.iW * 0.3) and y >= int(self.iH * 0.7)
		elif region == 13:
			return x >= int(self.iW * 0.7) and y >= int(self.iH * 0.7)

		return False

	def _get_team_start_radius_plots(self, iTeam, radius):
		"Return unique plots near all starts on a team."
		plots = []
		used = {}

		if radius < 0:
			radius = 0

		for iPlayer in range(self.gc.getMAX_CIV_PLAYERS()):
			pPlayer = self.gc.getPlayer(iPlayer)
			if pPlayer.isEverAlive() and pPlayer.getTeam() == iTeam:
				pStart = pPlayer.getStartingPlot()
				if pStart and not pStart.isNone():
					sx = pStart.getX()
					sy = pStart.getY()
					for dx in range(-radius, radius + 1):
						for dy in range(-radius, radius + 1):
							nx = sx + dx
							ny = sy + dy
							if nx >= 0 and nx < self.iW and ny >= 0 and ny < self.iH:
								if plotDistance(sx, sy, nx, ny) <= radius:
									key = ny * self.iW + nx
									if not used.has_key(key):
										pPlot = self.map.plot(nx, ny)
										if not pPlot.isNone():
											used[key] = 1
											plots.append(pPlot)

		return plots

	def _start_plot_lookup(self):
		"Return actual living-player start coordinates."
		startLookup = {}
		for i in range(self.gc.getMAX_CIV_PLAYERS()):
			player = self.gc.getPlayer(i)
			if player.isEverAlive():
				pStart = player.getStartingPlot()
				if pStart and not pStart.isNone():
					startLookup[(pStart.getX(), pStart.getY())] = 1
		return startLookup

	def _is_player_start_plot(self, pPlot, startLookup):
		"Return true for flagged or actual player starts."
		if pPlot.isStartingPlot():
			return True
		return startLookup.has_key((pPlot.getX(), pPlot.getY()))

	# Bonus compatibility helpers
	def _has_adjacent_bonus(self, pPlot):
		"Return true when any neighboring plot has a bonus."
		directions = (
			DirectionTypes.DIRECTION_NORTH,
			DirectionTypes.DIRECTION_NORTHEAST,
			DirectionTypes.DIRECTION_EAST,
			DirectionTypes.DIRECTION_SOUTHEAST,
			DirectionTypes.DIRECTION_SOUTH,
			DirectionTypes.DIRECTION_SOUTHWEST,
			DirectionTypes.DIRECTION_WEST,
			DirectionTypes.DIRECTION_NORTHWEST
		)
		for eDirection in directions:
			pAdjacent = plotDirection(pPlot.getX(), pPlot.getY(), eDirection)
			if pAdjacent is None: continue
			if pAdjacent.isNone(): continue
			if pAdjacent.getBonusType(-1) != -1: return True
		return False

	def _valid_bonus_plots(self, region_plots, iBonus):
		"Return empty non-start plots that can hold a bonus."
		validPlots = []
		startLookup = self._start_plot_lookup()
		for pPlot in region_plots:
			if pPlot.getBonusType(-1) != -1: continue
			if self._is_player_start_plot(pPlot, startLookup): continue
			if not pPlot.canHaveBonus(iBonus, True): continue
			validPlots.append(pPlot)
		return validPlots

	def _bonus_is_water(self, iBonus):
		"Return true when a bonus belongs on coast or ocean."
		bonusInfo = self.gc.getBonusInfo(iBonus)
		iCoast = self.gc.getInfoTypeForString("TERRAIN_COAST")
		iOcean = self.gc.getInfoTypeForString("TERRAIN_OCEAN")

		if iCoast != -1:
			if bonusInfo.isTerrain(iCoast):
				return True
		if iOcean != -1:
			if bonusInfo.isTerrain(iOcean):
				return True
		return False

	def _bonus_matches_plot_type(self, pPlot, iBonus):
		"Return true when a bonus matches land or water shape."
		bonusInfo = self.gc.getBonusInfo(iBonus)

		if self._bonus_is_water(iBonus):
			return pPlot.isWater()

		if pPlot.isWater() or pPlot.isPeak():
			return False

		if pPlot.isHills():
			return bonusInfo.isHills()

		return bonusInfo.isFlatlands()

	def _is_bonus_appropriate_for_plot(self, bonus_id, pPlot):
		"Return true when a bonus fits the plot terrain, feature, and topography."
		info = self.gc.getBonusInfo(bonus_id)

		if pPlot.isHills():
			if not info.isHills(): return False
		else:
			if not info.isFlatlands(): return False

		if not info.isTerrain(pPlot.getTerrainType()):
			return False

		iFeature = pPlot.getFeatureType()
		if iFeature != -1:
			if not info.isFeature(iFeature):
				return False

		return True

	# Start-radius placement
	def place_bonus_in_radius(self, bonus_list, iTargetCount=1, iCopies=1, radius=5, bLimitToTeamRegion=False):
		"Ensure selected bonus types exist near each player start."
		if iTargetCount < 1: iTargetCount = 1
		if iCopies < 1: iCopies = 1

		ids = []
		for b in bonus_list:
			ids.append(self._bonus_id(b))

		players = []
		startLookup = self._start_plot_lookup()
		for i in range(self.gc.getMAX_CIV_PLAYERS()):
			player = self.gc.getPlayer(i)
			if player.isEverAlive():
				pStart = player.getStartingPlot()
				if pStart and not pStart.isNone():
					players.append((player.getID(), player.getTeam(), pStart.getX(), pStart.getY(), pStart.getArea()))

		for (pid, iTeam, sx, sy, iStartArea) in players:
			present = {}

			for dx in range(-radius, radius + 1):
				for dy in range(-radius, radius + 1):
					nx, ny = sx + dx, sy + dy
					if 0 <= nx < self.iW and 0 <= ny < self.iH:
						if plotDistance(sx, sy, nx, ny) <= radius:
							pPlot = self.map.plot(nx, ny)
							if pPlot.getArea() != iStartArea: continue
							if bLimitToTeamRegion and not self._plot_in_team_region(pPlot, iTeam): continue
							iBonus = pPlot.getBonusType(TeamTypes.NO_TEAM)
							if iBonus in ids:
								present[iBonus] = 1

			iPresent = len(present.keys())
			if iPresent >= iTargetCount:
				print "IB radius bonus skipped player %d. Found %d existing bonus types" % (pid, iPresent)
				continue

			missing_ids = []
			for iBonus in ids:
				if not present.has_key(iBonus):
					missing_ids.append(iBonus)

			missing_ids = self._shuffle_list(missing_ids, "IB Radius Bonus Type")
			iNeededTypes = iTargetCount - iPresent
			if iNeededTypes > len(missing_ids): iNeededTypes = len(missing_ids)

			for iType in range(iNeededTypes):
				chosen_id = missing_ids[iType]
				placed = 0

				for iCopy in range(iCopies):
					tier1_plots = []
					for dx in range(-radius, radius + 1):
						for dy in range(-radius, radius + 1):
							nx, ny = sx + dx, sy + dy
							if 0 <= nx < self.iW and 0 <= ny < self.iH:
								if plotDistance(sx, sy, nx, ny) <= radius:
									pPlot = self.map.plot(nx, ny)
									if pPlot.getArea() != iStartArea: continue
									if bLimitToTeamRegion and not self._plot_in_team_region(pPlot, iTeam): continue
									if self._is_player_start_plot(pPlot, startLookup) or pPlot.getBonusType(-1) != -1: continue
									if pPlot.isWater() or pPlot.isPeak(): continue

									if self._is_bonus_appropriate_for_plot(chosen_id, pPlot):
										tier1_plots.append(pPlot)

					target_plot = None
					if len(tier1_plots) > 0:
						target_plot = tier1_plots[self.dice.get(len(tier1_plots), "IB Radius T1")]
					else:
						emergency_plots = []
						for dx in range(-radius, radius + 1):
							for dy in range(-radius, radius + 1):
								nx, ny = sx + dx, sy + dy
								if 0 <= nx < self.iW and 0 <= ny < self.iH:
									if plotDistance(sx, sy, nx, ny) <= radius:
										pPlot = self.map.plot(nx, ny)
										if pPlot.getArea() != iStartArea: continue
										if bLimitToTeamRegion and not self._plot_in_team_region(pPlot, iTeam): continue
										if not pPlot.isWater() and not pPlot.isPeak() and not self._is_player_start_plot(pPlot, startLookup):
											if pPlot.getBonusType(-1) == -1:
												emergency_plots.append(pPlot)

						if len(emergency_plots) > 0:
							target_plot = emergency_plots[self.dice.get(len(emergency_plots), "IB Radius Emergency")]

					if target_plot:
						target_plot.setBonusType(chosen_id)
						bonus_name = self.gc.getBonusInfo(chosen_id).getType()
						self._debug_sign(target_plot, "IB radius " + bonus_name + " P" + str(pid))
						print "IB radius placed %s for player %d at (%d, %d)" % (bonus_name, pid, target_plot.getX(), target_plot.getY())
						placed += 1

				if placed < iCopies:
					print "IB radius placed only %d of %d copies for player %d" % (placed, iCopies, pid)

	# Mapwide food placement
	def ensure_bonus_per_grid(self, bonusNames, iGridSize):
		"Ensure each map grid block has one listed land food bonus."
		if iGridSize <= 0:
			return

		bonusIDs = self._bonus_ids_from_names(bonusNames)
		bonusLookup = {}
		for iBonus in bonusIDs:
			bonusLookup[iBonus] = 1

		startLookup = self._start_plot_lookup()
		iBlocksChecked = 0
		iBlocksSatisfied = 0
		iPlaced = 0
		iBlocked = 0

		for xMin in range(0, self.iW, iGridSize):
			for yMin in range(0, self.iH, iGridSize):
				iBlocksChecked += 1
				xMax = xMin + iGridSize
				yMax = yMin + iGridSize
				if xMax > self.iW: xMax = self.iW
				if yMax > self.iH: yMax = self.iH

				iExisting = 0
				plots = []
				for x in range(xMin, xMax):
					for y in range(yMin, yMax):
						pPlot = self.map.plot(x, y)
						if bonusLookup.has_key(pPlot.getBonusType(-1)):
							iExisting += 1
						plots.append(pPlot)

				if iExisting > 0:
					iBlocksSatisfied += 1
					continue

				plots = self._shuffle_list(plots, "IB Map Food Plot Shuffle")
				shuffledBonusIDs = self._shuffle_list(bonusIDs, "IB Map Food Bonus Shuffle")
				bPlaced = False
				for pPlot in plots:
					if pPlot.getBonusType(-1) != -1: continue
					if pPlot.isWater() or pPlot.isPeak(): continue
					if self._is_player_start_plot(pPlot, startLookup): continue
					if self._has_adjacent_bonus(pPlot): continue
					for iBonus in shuffledBonusIDs:
						if pPlot.canHaveBonus(iBonus, True):
							pPlot.setBonusType(iBonus)
							self._debug_sign(pPlot, "IB map food " + self._bonus_name_from_id(iBonus))
							iPlaced += 1
							bPlaced = True
							break
					if bPlaced:
						break

				if not bPlaced:
					iBlocked += 1

		print "IB map food scan: checked %d blocks, satisfied %d, placed %d, blocked %d" % (iBlocksChecked, iBlocksSatisfied, iPlaced, iBlocked)

	# Start-BFC food placement
	def place_bonus_in_BFC(self, bonusNames, iTargetCount, bCheckExisting):
		"Ensure each start BFC has the requested listed bonuses."
		if iTargetCount <= 0:
			return

		bonusIDs = self._bonus_ids_from_names(bonusNames)
		iPlains = self.gc.getInfoTypeForString("TERRAIN_PLAINS")
		iFloodplains = self.gc.getInfoTypeForString("FEATURE_FLOOD_PLAINS")

		bfcOffsets = []
		for dx in range(-2, 3):
			for dy in range(-2, 3):
				if dx == 0 and dy == 0: continue
				if abs(dx) == 2 and abs(dy) == 2: continue
				bfcOffsets.append((dx, dy))

		for iPlayer in range(self.gc.getMAX_CIV_PLAYERS()):
			pPlayer = self.gc.getPlayer(iPlayer)
			if not pPlayer.isEverAlive(): continue
			pStart = pPlayer.getStartingPlot()
			if pStart is None: continue
			if pStart.isNone(): continue
			iStartArea = pStart.getArea()

			iExisting = 0
			if bCheckExisting:
				for dx, dy in bfcOffsets:
					x = pStart.getX() + dx
					y = pStart.getY() + dy
					if x < 0 or x >= self.iW: continue
					if y < 0 or y >= self.iH: continue
					pPlot = self.map.plot(x, y)
					if pPlot.getArea() != iStartArea: continue
					if pPlot.isStartingPlot(): continue
					if pPlot.getBonusType(-1) in bonusIDs:
						iExisting += 1

			iNeeded = iTargetCount - iExisting
			for i in range(iNeeded):
				shuffledBonusIDs = self._shuffle_list(bonusIDs, "IB Start Bonus Shuffle")
				bPlaced = False

				for iBonus in shuffledBonusIDs:
					validPlots = []
					for dx, dy in bfcOffsets:
						x = pStart.getX() + dx
						y = pStart.getY() + dy
						if x < 0 or x >= self.iW: continue
						if y < 0 or y >= self.iH: continue
						pPlot = self.map.plot(x, y)
						if pPlot.getArea() != iStartArea: continue
						if pPlot.isStartingPlot(): continue
						if pPlot.getBonusType(-1) != -1: continue
						if pPlot.isWater() or pPlot.isPeak(): continue
						if self._is_bonus_appropriate_for_plot(iBonus, pPlot):
							validPlots.append(pPlot)

					if len(validPlots) > 0:
						pTarget = validPlots[self.dice.get(len(validPlots), "IB Start Bonus Plot")]
						iFeature = pTarget.getFeatureType()
						if iFeature != -1 and iFeature != iFloodplains:
							if not pTarget.canHaveBonus(iBonus, True):
								pTarget.setFeatureType(FeatureTypes.NO_FEATURE, -1)
						pTarget.setBonusType(iBonus)
						self._debug_sign(pTarget, "IB start bonus P%d %s" % (iPlayer, self._bonus_name_from_id(iBonus)))
						bPlaced = True
						break

				if not bPlaced:
					emergencyPlots = []
					for dx, dy in bfcOffsets:
						x = pStart.getX() + dx
						y = pStart.getY() + dy
						if x < 0 or x >= self.iW: continue
						if y < 0 or y >= self.iH: continue
						pPlot = self.map.plot(x, y)
						if pPlot.getArea() != iStartArea: continue
						if pPlot.isStartingPlot(): continue
						if pPlot.getBonusType(-1) != -1: continue
						if pPlot.isWater() or pPlot.isPeak(): continue
						if pPlot.calculateNatureYield(YieldTypes.YIELD_FOOD, TeamTypes.NO_TEAM, False) == 0:
							emergencyPlots.append(pPlot)
						elif pPlot.getFeatureType() == iFloodplains:
							emergencyPlots.append(pPlot)

					if len(emergencyPlots) > 0:
						pTarget = emergencyPlots[self.dice.get(len(emergencyPlots), "IB Start Bonus Emergency Plot")]
						pTarget.setPlotType(PlotTypes.PLOT_LAND, True, True)
						pTarget.setTerrainType(iPlains, True, True)
						pTarget.setFeatureType(FeatureTypes.NO_FEATURE, -1)

						for iBonus in shuffledBonusIDs:
							if self._is_bonus_appropriate_for_plot(iBonus, pTarget):
								pTarget.setBonusType(iBonus)
								self._debug_sign(pTarget, "IB emergency start bonus P%d %s" % (iPlayer, self._bonus_name_from_id(iBonus)))
								bPlaced = True
								break

						if not bPlaced:
							pTarget.setBonusType(shuffledBonusIDs[0])
							self._debug_sign(pTarget, "IB fallback start bonus P%d %s" % (iPlayer, self._bonus_name_from_id(shuffledBonusIDs[0])))

	# Team-region balancing
	def _fallback_bonus_plots(self, region_plots, iBonus, bMatchPlotType):
		"Return relaxed candidate plots for team-region placement."
		bWaterBonus = self._bonus_is_water(iBonus)
		fallbackPlots = []
		startLookup = self._start_plot_lookup()
		for pPlot in region_plots:
			if pPlot.getBonusType(-1) != -1: continue
			if self._is_player_start_plot(pPlot, startLookup): continue
			if bMatchPlotType:
				if not self._bonus_matches_plot_type(pPlot, iBonus): continue
			else:
				if bWaterBonus:
					if not pPlot.isWater(): continue
				else:
					if pPlot.isWater() or pPlot.isPeak(): continue
			fallbackPlots.append(pPlot)
		return fallbackPlots

	def _place_bonus_copies(self, region_plots, iBonus, iCopies, regionName, bonusName, iPlayerCount):
		"Place bonus copies through normal and fallback candidates."
		if iCopies < 1: iCopies = 1

		validPlots = self._valid_bonus_plots(region_plots, iBonus)
		validPlots = self._shuffle_list(validPlots, "IB Region Bonus Placement")

		placed = 0
		for pPlot in validPlots:
			if placed >= iCopies: break
			pPlot.setBonusType(iBonus)
			self._debug_sign(pPlot, "IB added " + bonusName + " in " + regionName + " P" + str(iPlayerCount))
			placed += 1

		if placed < iCopies:
			print "IB using relaxed placement for %s in %s, valid plots exhausted" % (bonusName, regionName)
			relaxedPlots = self._fallback_bonus_plots(region_plots, iBonus, True)
			relaxedPlots = self._shuffle_list(relaxedPlots, "IB Relaxed Region Bonus Placement")
			for pPlot in relaxedPlots:
				if placed >= iCopies: break
				pPlot.setBonusType(iBonus)
				self._debug_sign(pPlot, "IB relaxed " + bonusName + " in " + regionName + " P" + str(iPlayerCount))
				placed += 1

		if placed < iCopies:
			print "IB using last-ditch placement for %s in %s, relaxed plots exhausted" % (bonusName, regionName)
			fallbackPlots = self._fallback_bonus_plots(region_plots, iBonus, False)
			fallbackPlots = self._shuffle_list(fallbackPlots, "IB Last Ditch Region Bonus Placement")
			for pPlot in fallbackPlots:
				if placed >= iCopies: break
				pPlot.setBonusType(iBonus)
				self._debug_sign(pPlot, "IB fallback " + bonusName + " in " + regionName + " P" + str(iPlayerCount))
				placed += 1

		return placed

	def _wipe_bonus_types_in_plots(self, region_plots, bonusIDs, regionName):
		"Remove listed bonus types from a plot collection."
		removeLookup = {}
		for iBonus in bonusIDs:
			removeLookup[iBonus] = 1

		iRemoved = 0
		for pPlot in region_plots:
			iBonus = pPlot.getBonusType(-1)
			if removeLookup.has_key(iBonus):
				self._debug_sign(pPlot, "IB removed " + self._bonus_name_from_id(iBonus) + " in " + regionName)
				pPlot.setBonusType(-1)
				iRemoved += 1

		if iRemoved > 0:
			print "IB wiped %d listed bonuses in %s" % (iRemoved, regionName)
		return iRemoved

	def place_balanced_team_resource(self, iTeam, bonusNames, iTargetCount, iCopies, bPlaceNear=False, radius=5):
		"Balance a resource group across one team region."
		# Replaces the listed bonus group inside one team's half-map, then
		# places a random subset back into that team region.  This keeps each
		# team supplied from the same resource group without requiring the same
		# exact bonus types on every side.
		#
		# iTeam: team id from teamHalfMap.
		# bonusNames: list of XML bonus type names eligible for this group.
		# iTargetCount: number of different bonus types to attempt for the team.
		# iCopies: number of copies to place for each selected bonus type.
		# bPlaceNear/radius: if set, place inside player start radii instead of
		# the full team half-map after wiping the full region.
		bonusIDs = self._bonus_ids_from_names(bonusNames)
		regionName = "team " + str(iTeam)
		wipeRegionName = regionName

		# Always wipe the full team region so the original map generator cannot
		# leave an uneven advantage from this bonus group behind.
		wipe_plots = self._get_team_region_plots(iTeam)
		self._wipe_bonus_types_in_plots(wipe_plots, bonusIDs, wipeRegionName)

		if bPlaceNear:
			# Semi-strategic balancing uses the tighter start radius so every
			# player on the team has practical access instead of only a remote
			# resource somewhere in the team's half-map.
			region_plots = self._get_team_start_radius_plots(iTeam, radius)
			regionName = regionName + " near starts"
		else:
			region_plots = wipe_plots
		iPlayerCount = self._get_player_count_for_team(iTeam)

		if len(region_plots) == 0:
			print "IB balance found no plots for %s" % regionName
			return 0

		bonusIDs = self._shuffle_list(bonusIDs, "IB Region Bonus Types")
		iNeeded = iTargetCount
		if iNeeded > len(bonusIDs): iNeeded = len(bonusIDs)

		# Choose up to iTargetCount different resource types from the group, then
		# place iCopies of each through the normal/relaxed/fallback placement path.
		iAttempted = 0
		for i in range(iNeeded):
			iBonus = bonusIDs[i]
			self._place_bonus_copies(region_plots, iBonus, iCopies, regionName, self._bonus_name_from_id(iBonus), iPlayerCount)
			iAttempted += 1

		# Return the number of bonus types attempted, not the number of copies
		# successfully placed.
		return iAttempted


def revealStartingArea(iRadius=3):
	gc = CyGlobalContext()
	map = CyMap()
	iW = map.getGridWidth()
	iH = map.getGridHeight()
	for iPlayer in range(gc.getMAX_CIV_PLAYERS()):
		pPlayer = gc.getPlayer(iPlayer)
		if not pPlayer.isEverAlive(): continue
		pStart = pPlayer.getStartingPlot()
		if pStart is None: continue
		if pStart.isNone(): continue
		iTeam = pPlayer.getTeam()
		sx = pStart.getX()
		sy = pStart.getY()
		for dx in range(-iRadius, iRadius + 1):
			for dy in range(-iRadius, iRadius + 1):
				nx = sx + dx
				ny = sy + dy
				if nx < 0 or nx >= iW: continue
				if ny < 0 or ny >= iH: continue
				if plotDistance(sx, sy, nx, ny) <= iRadius:
					map.plot(nx, ny).setRevealed(iTeam, True, False, -1)

def normalizeAddExtras():
	gc = CyGlobalContext()
	map = CyMap()
	dice = gc.getGame().getMapRand()
	# Recalculate to ensure accurate terrain/water detection
	map.recalculateAreas()
	# Instantiate the Generalized Manager
	rm = ResourceManager(map, gc, dice)
	
	bTeamerBalancingOption = map.getCustomMapOption(5)
	iMapFoodOption = map.getCustomMapOption(7)
	iStartFoodOption = map.getCustomMapOption(8)
	iStrategicOption = map.getCustomMapOption(10)
	
	LandFoodBonus = ["BONUS_WHEAT", "BONUS_RICE", "BONUS_CORN", "BONUS_COW", "BONUS_SHEEP", "BONUS_PIG", "BONUS_DEER", "BONUS_BANANA"]
	StartLandFoodBonus = ["BONUS_WHEAT", "BONUS_RICE", "BONUS_CORN", "BONUS_COW", "BONUS_SHEEP", "BONUS_PIG"]
	
	# bTeamPlacement is our global variable from the start plot logic
	if bTeamPlacement and bTeamerBalancingOption == 1:
		print "PY: Teamer balancing regional resource groups..."
		
		Strategics = ["BONUS_IRON", "BONUS_COPPER", "BONUS_HORSE"]
		SemiStrategics = ["BONUS_IVORY", "BONUS_STONE", "BONUS_MARBLE"]
		PreciousMetals = ["BONUS_GOLD", "BONUS_SILVER", "BONUS_GEMS"]
		EarlyHappiness = ["BONUS_FUR", "BONUS_WINE"]
		CalendarBonus = ["BONUS_SPICES", "BONUS_SUGAR", "BONUS_DYE", "BONUS_INCENSE", "BONUS_SILK"]
		WaterBonus = ["BONUS_CRAB", "BONUS_WHALE"]

		# 1. Global Swap
		rm.swap_resources("BONUS_IVORY", None)
		
		# BonusList, # Types, Count, Radius
		if iStrategicOption == 1:
			rm.place_bonus_in_radius(["BONUS_IRON"], 1, 1, radius=4, bLimitToTeamRegion=True)
			rm.place_bonus_in_radius(["BONUS_COPPER", "BONUS_HORSE"], 1, 1, radius=5, bLimitToTeamRegion=True)
		elif iStrategicOption == 2:
			rm.place_bonus_in_radius(["BONUS_IRON", "BONUS_COPPER", "BONUS_HORSE"], 3, 1, radius=5, bLimitToTeamRegion=True)

		# 2. Place Balanced: Bonus list per team region
		sortedTeams = teamHalfMap.keys()
		sortedTeams.sort()
		for iTeam in sortedTeams:
			iPlayerCount = rm._get_player_count_for_team(iTeam)
			iRoundedDown = int(0.5*iPlayerCount)
			iRoundedUp = int(0.5*iPlayerCount + 1)
			if iRoundedDown < 1: iRoundedDown = 1
			# iTeam, BonusList, # Types, Count
			rm.place_balanced_team_resource(iTeam, CalendarBonus, 4, iRoundedDown)
			rm.place_balanced_team_resource(iTeam, PreciousMetals, 3, iRoundedUp)
			rm.place_balanced_team_resource(iTeam, EarlyHappiness, 2, iRoundedUp)
			# rm.place_balanced_team_resource(iTeam, WaterBonus, 2, iRoundedDown)
			rm.place_balanced_team_resource(iTeam, SemiStrategics, 3, iRoundedDown, bPlaceNear=True, radius=5)

	else:
		if iStrategicOption == 1:
			rm.place_bonus_in_radius(["BONUS_IRON"], 1, 1, radius=4, bLimitToTeamRegion=False)
			rm.place_bonus_in_radius(["BONUS_COPPER", "BONUS_HORSE"], 1, 1, radius=5, bLimitToTeamRegion=False)
		elif iStrategicOption == 2:
			rm.place_bonus_in_radius(["BONUS_IRON", "BONUS_COPPER", "BONUS_HORSE"], 3, 1, radius=5, bLimitToTeamRegion=False)
		# Let the DLL handle normal extras when custom team balancing is off.
		CyPythonMgr().allowDefaultImpl()

	if iMapFoodOption != 0:
		print "PY: Inland Bridge ensuring mapwide land food bonuses..."
		rm.ensure_bonus_per_grid(LandFoodBonus, iMapFoodOption + 3)
	if iStartFoodOption > 0:
		print "PY: Inland Bridge adding starting plot food bonuses..."
		rm.place_bonus_in_BFC(StartLandFoodBonus, iStartFoodOption, True)
	
	
	# Map reveal option
	iRevealOption = map.getCustomMapOption(9)
	iRevealRadius = 0
	if iRevealOption == 1:
		iRevealRadius = 2
	elif iRevealOption == 2:
		iRevealRadius = 3
	elif iRevealOption == 3:
		iRevealRadius = 4
	
	if iRevealRadius > 0:
		revealStartingArea(iRevealRadius)
