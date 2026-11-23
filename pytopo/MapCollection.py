# Copyright (C) 2009-2025 by Akkana Peck.
# You are free to use, share or modify this program under
# the terms of the GPLv2 or, at your option, any later GPL.

"""MapCollection: the base class for all pytopo map collections.
"""

from __future__ import print_function

import os
import math

# For mypy
from .MapWindow import MapWindow
from typing import Any


class MapCollection (object):

    """A MapCollection is a set of maplet tiles on disk,
combined with knowledge about the geographic coordinates
and scale of those tiles so they can be drawn in a map window.

Child classes implementing MapCollection must define functions
__init__, get_maplet, draw_map.
"""

    def __init__(self, _name:str, _location:str):
        self.name = _name
        self.location = _location

        # Some MapCollections do their own drawing.
        # To do that, they need a MapWindow object.
        # Be sure to set this!
        self.mapwin:MapWindow|None = None

        # Opacity defaults to 1, but some subclasses may define
        # ways of drawing with less than full opacity.
        self.opacity = 1.

        # Set some defaults so that we can test pytopo with a null collection:
        self.img_width = 100
        self.img_height = 100
        self.xscale = 100.
        self.yscale = 100.

        # Default zoom level
        self.zoomlevel = 12

        # Child classes must set maxzoom:
        self.maxzoom = 20

        self.Debug = False

    def __repr__(self):
        return 'MapCollection %s (%s)' % (self.name,
                                          os.path.basename(self.location))

    def get_maplet(self, longitude:float, latitude:float):
        """Returns pixbuf, x_offset, y_offset, filename:

         - the pixbuf for the maplet image (or null)
         - the offset in pixels into the image for the given coordinates,
           from top left.
        """
        return None, 0, 0, None

    def get_maplet_by_number(self, xtile:int, ytile:int):
        """Returns pixbuf, filename
        """
        return None, None

    def draw_map(self, center_lon:float, center_lat:float, drawwin:Any):
        """Draw a map in a window, centered around the specified coordinates.
        drawwin is a DrawWin object.
        """
        return

    def draw_attribution(self, drawwin:Any):
        """Draw attribution/copyright for the map tiles used in this collection.
        """
        return

    def zoom(self, amount, latitude:float=45.):
        """Zoom by the given number of steps (positive to zoom in,
        negative to zoom out). Pass amount=0 to recalculate/redraw.
        Some map collections need to know latitude to determine scale.
        """
        return

    def zoom_to(self, newzoom:int, latitude:float=45.):
        """Zoom to a specific zoom level and recalculate scales.
        Some map collections need to know latitude to determine scale.
        """
        return

    def exists(self):
        """Does the collection have its map files in place?"""
        self.location = os.path.expanduser(self.location)
        return os.access(self.location, os.X_OK)

    # Spherical Mercator code,
    # from http://wiki.openstreetmap.org/wiki/Mercator#Python
    def y2lat(self, a:int):
        """Spherical Mercator conversion to latitude (decimal degrees)"""
        return (180.0 / math.pi
                * (2.0 * math.atan(math.exp(a * math.pi / 180.0))
                   - math.pi / 2.0))

    def lat2y(self, a:int) -> float:
        """Spherical Mercator conversion from latitude (decimal degrees)"""
        return (180.0 / math.pi
                * math.log(math.tan(math.pi / 4.0
                                    + a * (math.pi / 180.0) / 2.0)))

    def latlon2xy(self, lat:float, lon:float,
                  center_lat:float, center_lon:float,
                  win_width:int, win_height:int) -> tuple[int, int]:
        """Convert a coordinate to a position in a map window.
           at the Collection's current zoom level
           and the center coordinate and pixel size of the window.
           Return x, y.
           This works okay at 5 and above, but fails for zoomlevels 2-4
           because of projection issues.
           MAP COLLECTIONS SHOULD OVERRIDE THIS WITH A BETTER CALCULATION
           THAT TAKES PROJECTION INTO ACCOUNT.
        """
        # xscale is pixels/degree, which we shouldn't even use because it
        # varies depending on coordinate and projection.
        return (int((lon - center_lon) * self.xscale + win_width / 2),
                int((center_lat - lat) * self.yscale + win_height / 2))

    def zoom_to_bounds(self, *args):
        """Zoom to a reasonable level for the given bounds,
           which may be either a TrackPoints.BoundingBox
           or minlon, minlat, maxlon, maxlat.
        """
        if len(args) == 1:
            minlon, minlat, maxlon, maxlat = args[0].as_tuple()
        elif len(args) == 4:
            minlon, minlat, maxlon, maxlat = args

        else:
            raise RuntimeError("MapCollection.zoom_to_bounds: Wrong number of arguments, %d" % len(args))

        # http://gis.stackexchange.com/questions/19632/how-to-calculate-the-optimal-zoom-level-to-display-two-or-more-points-on-a-map
        # Find spherical Mercator distances:
        xdist = maxlon - minlon
        ydist = self.lat2y(maxlat) - self.lat2y(minlat)
        # The equator is about 40m meters long projected and tiles are
        # 256 pixels wide, so the pixel length of that map at a given
        # zoom level is about 256 * distance/40000000 * 2^zoom.
        # But it needs another factor of 100000, determined empirically.
        mult = 256. * 100000. / 40000000.

        # Start at zoom level 2. I don't know what zoomlevel 1 is good for,
        # but 2 shows the whole planet.
        # The code will use z-1, so set z to 3 to limit to zoom level 2.
        z = 3

        # Handle the case of a single point
        if xdist == 0 and ydist == 0:
            print("Single point! Defaulting to zoom level 12")
            self.zoom_to(12)
            return

        while z <= self.maxzoom:
            powz = pow(2, z)
            w = xdist * mult * powz
            h = ydist * mult * powz
            # print z, ": Size", w, "x", h
            if w > 800 or h > 600:
                self.zoom_to(z-1)
                return
            z += 1
        print("Couldn't fit bounding box; using maximum zoom")
        self.zoom_to(self.maxzoom)
