from dataclasses import dataclass
from math import sqrt

@dataclass(frozen=True)
class PolyformCell(object):
    '''
        Base class for a single polyform cell making up a larger piece or board.
        Could be square, triangular, hexagonal, etc.
    '''
    x: int
    y: int

    def __add__(self, other):
        '''
            Returns the cell reached by offsetting this cell by the given cell coordinates.
        '''
        return NotImplemented
    
    def __sub__(self, other):
        return NotImplemented

    def rotateCCW(self, originParity):
        '''
            Returns the cell reached by rotating this cell counterclockwise about (0, 0).
        '''
        return NotImplemented
    
    def rotateCW(self, originParity):
        '''
            Returns the cell reached by rotating this cell clockwise about (0, 0).
        '''
        return NotImplemented
    
    def flip(self, originParity):
        '''
            Returns the cell reached by flipping this cell across the line x = 0.
        '''
        return NotImplemented
    
    def polyPoints(self, x0, y0, scale, originParity):
        '''
            Returns a list of points (x, y) representing the corners of the 
            polygonal realization of this cell in the grid specified by `x0`, 
            `y0` and `scale`.
            (`x0`, `y0`) is the center of the cell with index (0, 0). 
            `scale` is the distance between the centers of adjacent cells.
        '''
        return NotImplemented
    
    def centerPoint(self, x0, y0, scale, originParity):
        '''
            Returns the point at the center of the realization of this cell 
            in the grid specified by `x0`, `y0` and `scale`.
            (`x0`, `y0`) is the center of the cell with index (0, 0).
        '''
        return NotImplemented
    
    def getParity(self, originParity):
        '''
			Returns the parity of this cell, in the grid where the parity of 
            (0, 0) is `originParity`
        '''
        return 0
    
    @classmethod
    def rotateParityCW(cls, parity):
        '''
			Returns the new parity when cells with the given parity are 
            rotated clockwise
        '''
        return parity
    
    @classmethod
    def rotateParityCCW(cls, parity):
        return parity
    
    @classmethod
    def flipParity(cls, parity):
        return parity

    def edgeNeighbors(self, originParity):
        '''
            Returns a list of all cells that share an edge with this cell
        '''
        return NotImplemented
    
    def allNeighbors(self, originParity):
        '''
            Returns a list of all cells that border this cell, including 
            through a corner
        '''
        return NotImplemented
    
    def getNumRotations(self, originParity):
        return NotImplemented
    
    def getWeight(self, originParity):
        return 1

class CartesianCell(PolyformCell):
    '''
        Implementation of square cells for e.g. polyonimoes.
    '''
    def __add__(self, other):
        return CartesianCell(self.x + other.x, self.y + other.y)
    def __sub__(self, other):
        return CartesianCell(self.x - other.x, self.y - other.y)
    
    def __str__(self):
        return f"CartesianCell({self.x}, {self.y})"
    
    def rotateCCW(self, originParity):
        return CartesianCell(self.y, -self.x)
    
    def rotateCW(self, originParity):
        return CartesianCell(-self.y, self.x)
    
    def flip(self, originParity):
        return CartesianCell(-self.x, self.y)
    
    def polyPoints(self, x0, y0, scale, originParity):
        X, Y = x0 + scale * (self.x - 0.5), y0 + scale * (self.y - 0.5)
        return [(X, Y), (X, Y + scale), (X + scale, Y + scale), (X + scale, Y)]
    
    def centerPoint(self, x0, y0, scale, originParity):
        # center of the cell at (0, 0) is (0, 0)
        return x0 + scale * self.x, y0 + scale * self.y
    
    def edgeNeighbors(self, originParity):
        return [CartesianCell(self.x - 1, self.y),
                CartesianCell(self.x,     self.y - 1),
                CartesianCell(self.x + 1, self.y),
                CartesianCell(self.x,     self.y + 1)]
    
    def getNumRotations(self, originParity):
        return 4
    
class TriangularCell(PolyformCell):
    '''
		Implementation of triangular cells for polyiamonds.
    '''
    def __add__(self, other):
        return TriangularCell(self.x + other.x, self.y + other.y)
    def __sub__(self, other):
        return TriangularCell(self.x - other.x, self.y - other.y)
    
    def rotateCCW(self, originParity):
        X, Y = self.centerPoint(0, 0, 1, originParity)
        X2, Y2 = X / 2 + Y * sqrt(3) / 2, Y / 2 - X * sqrt(3) / 2
        if self.getParity(originParity) == 0:
            return TriangularCell(int((X2 + 0.1) // (sqrt(3) / 2)), int((Y2 + 0.5) // 1.5))
        else:
            return TriangularCell(int((X2 + 0.1) // (sqrt(3) / 2)), int((Y2 + 1.0) // 1.5))
    
    def rotateCW(self, originParity):
        X, Y = self.centerPoint(0, 0, 1, originParity)
        X2, Y2 = X / 2 - Y * sqrt(3) / 2, Y / 2 + X * sqrt(3) / 2
        if self.getParity(originParity) == 0:
            return TriangularCell(int((X2 + 0.1) // (sqrt(3) / 2)), int((Y2 + 0.5) // 1.5))
        else:
            return TriangularCell(int((X2 + 0.1) // (sqrt(3) / 2)), int((Y2 + 1.0) // 1.5))

    def flip(self, originParity):
        return TriangularCell(-self.x, self.y)
    
    def polyPoints(self, x0, y0, scale, originParity):
        X, Y = self.centerPoint(x0, y0, scale, originParity)
        # direction is 1 if upward-pointing, -1 if downward-pointing
        direction = 1 - 2 * self.getParity(originParity)
        return [(X, Y + direction * scale),
                (X + scale * sqrt(3) / 2, Y - direction * scale * 0.5),
                (X - scale * sqrt(3) / 2, Y - direction * scale * 0.5)]
    
    def centerPoint(self, x0, y0, scale, originParity):
        direction = 1 - 2 * originParity
        return x0 + scale * self.x * sqrt(3) / 2, y0 + scale * (self.y * 1.5 + direction * ((self.x + self.y) % 2) * 0.5)
    
    def getParity(self, originParity):
        return (originParity + self.x + self.y) % 2
    
    @classmethod
    def rotateParityCW(cls, parity):
        return 1 - parity
    
    @classmethod
    def rotateParityCCW(cls, parity):
        return 1 - parity
    
    def edgeNeighbors(self, originParity):
        if self.getParity(originParity):
            return [TriangularCell(self.x - 1, self.y),
                    TriangularCell(self.x + 1, self.y),
                    TriangularCell(self.x,     self.y + 1)]
        else:
            return [TriangularCell(self.x - 1, self.y),
                    TriangularCell(self.x + 1, self.y),
                    TriangularCell(self.x,     self.y - 1)]
        
    def getNumRotations(self, originParity):
        return 6

class HexagonalCell(PolyformCell):
    '''
        Implementation of hexagonal cells with vertical straight sides for polyhexes.
    '''
    def __add__(self, other):
        return HexagonalCell(self.x + other.x, self.y + other.y)
    def __sub__(self, other):
        return HexagonalCell(self.x - other.x, self.y - other.y)

    def rotateCCW(self, originParity):
        # (1, 0) -> (0, 1) -> (-1, 1) -> (-1, 0) -> (0, -1) -> (1, -1)
        return HexagonalCell(-self.y, self.x + self.y)

    def rotateCW(self, originParity):
        # (1, 0) -> (1, -1) -> (0, -1) -> (-1, 0) -> (-1, 1) -> (0, 1)
        return HexagonalCell(self.x + self.y, -self.x)

    def flip(self, originParity):
        return HexagonalCell(-self.x - self.y, self.y)

    def polyPoints(self, x0, y0, scale, originParity):
        X, Y = self.centerPoint(x0, y0, scale, originParity)
        s = scale * sqrt(3) / 3
        return [(X, Y - s),
                (X + scale / 2, Y - s / 2),
                (X + scale / 2, Y + s / 2),
                (X, Y + s),
                (X - scale / 2, Y + s / 2),
                (X - scale / 2, Y - s / 2)]

    def centerPoint(self, x0, y0, scale, originParity):
        return x0 + scale * self.x + self.y * scale / 2, y0 + scale * self.y * sqrt(3) / 2
    
    def edgeNeighbors(self, originParity):
        return [HexagonalCell(self.x - 1, self.y),
                HexagonalCell(self.x,     self.y - 1),
                HexagonalCell(self.x + 1, self.y - 1),
                HexagonalCell(self.x + 1, self.y),
                HexagonalCell(self.x,     self.y + 1),
                HexagonalCell(self.x - 1, self.y + 1)]
    
    def getNumRotations(self, originParity):
        return 6
    
class QuarterSquareCell(PolyformCell):
    '''
		Implementation of cells for polyabolos. Each cell is one quarter of a square.
    '''
    def __add__(self, other):
        return QuarterSquareCell(self.x + other.x, self.y + other.y)
    def __sub__(self, other):
        return QuarterSquareCell(self.x - other.x, self.y - other.y)
    
    def rotateCCW(self, originParity):
        return QuarterSquareCell((self.y + originParity) // 4, -4 * self.x + ((self.y + originParity + 1) % 4) - QuarterSquareCell.rotateParityCCW(originParity))
    
    def rotateCW(self, originParity):
        return QuarterSquareCell(-((self.y + originParity) // 4), 4 * self.x + ((self.y + originParity - 1) % 4) - QuarterSquareCell.rotateParityCW(originParity))
    
    def flip(self, originParity):
        h, p = divmod(self.y + originParity, 4)
        return QuarterSquareCell(-self.x, 4 * h + [0, 3, 2, 1][p] - QuarterSquareCell.flipParity(originParity))
    
    @classmethod
    def rotateParityCCW(cls, parity):
        return (parity + 1) % 4
    
    @classmethod
    def rotateParityCW(cls, parity):
        return (parity - 1) % 4
    
    @classmethod
    def flipParity(cls, parity):
        return [0, 3, 2, 1][parity]
    
    def getParity(self, originParity):
        return (self.y + originParity) % 4
    
    def polyPoints(self, x0, y0, scale, originParity):
        h, p = divmod(self.y + originParity, 4)
        cx, cy = (x0 + scale * self.x, y0 + scale * h)
        if p == 0:
            return [(cx, cy),
                    (cx - scale / 2, cy - scale / 2),
                    (cx + scale / 2, cy - scale / 2)]
        elif p == 1:
            return [(cx, cy),
                    (cx - scale / 2, cy - scale / 2),
                    (cx - scale / 2, cy + scale / 2)]
        elif p == 2:
            return [(cx, cy),
                    (cx - scale / 2, cy + scale / 2),
                    (cx + scale / 2, cy + scale / 2)]
        else:
            return [(cx, cy),
                    (cx + scale / 2, cy - scale / 2),
                    (cx + scale / 2, cy + scale / 2)]
        
    def centerPoint(self, x0, y0, scale, originParity):
        h, p = divmod(self.y + originParity, 4)
        cx, cy = (x0 + scale * self.x, y0 + scale * h)
        offx = scale * 0.3 * [0, -1, 0, 1][p]
        offy = scale * 0.3 * [-1, 0, 1, 0][p]
        return (cx + offx, cy + offy)
    
    def edgeNeighbors(self, originParity):
        p = self.getParity(originParity)
        d = [[(0, -2), (0, 1), (0, 3)],
             [(0, -1), (0, 1), (-1, 2)],
             [(0, -1), (0, 1), (0, 2)],
             [(0, -3), (0, -1), (1, -2)]]
        return [QuarterSquareCell(self.x + dx, self.y + dy) for dx, dy in d[p]]

    def getNumRotations(self, originParity):
        return 4

    
class KagomeCell(PolyformCell):
    '''
		Implementation of cells in a kagome grid (trihexagonal tiling).
    '''
    def __add__(self, other):
        return KagomeCell(self.x + other.x, self.y + other.y)
    def __sub__(self, other):
        return KagomeCell(self.x - other.x, self.y - other.y)
    
    def rotateCCW(self, originParity):
        # (1, 0) -> (0, 1) -> (-1, 1) -> (-1, 0) -> (0, -1) -> (1, -1)
        return KagomeCell(-self.y, self.x + self.y)

    def rotateCW(self, originParity):
        # (1, 0) -> (1, -1) -> (0, -1) -> (-1, 0) -> (-1, 1) -> (0, 1)
        return KagomeCell(self.x + self.y, -self.x)

    def flip(self, originParity):
        return KagomeCell(-self.x - self.y, self.y)

    @classmethod
    def rotateParityCCW(cls, parity):
        return 3 - parity if parity else 0
    
    @classmethod
    def rotateParityCW(cls, parity):
        return 3 - parity if parity else 0
    
    @classmethod
    def flipParity(cls, parity):
        return 3 - parity if parity else 0
    
    def getParity(self, originParity):
        # 0 = hexagon, 1 = triangle on left, 2 = triangle on right
        return (originParity + self.x + 2 * self.y) % 3
    
    def polyPoints(self, x0, y0, scale, originParity):
        p = self.getParity(originParity)
        cx = 3 * ((originParity + self.x + 2 * self.y) // 3) - 1.5 * self.y - originParity
        cy = sqrt(3) / 2 * self.y
        if p == 0:
            return [(x0 + scale * (cx + 0.75), y0 + scale * (cy - sqrt(3) / 4)),
                    (x0 + scale * (cx + 0.75), y0 + scale * (cy + sqrt(3) / 4)),
                    (x0 + scale * cx,          y0 + scale * (cy + sqrt(3) / 2)),
                    (x0 + scale * (cx - 0.75), y0 + scale * (cy + sqrt(3) / 4)),
                    (x0 + scale * (cx - 0.75), y0 + scale * (cy - sqrt(3) / 4)),
                    (x0 + scale * cx,          y0 + scale * (cy - sqrt(3) / 2))]
        elif p == 1:
            return [(x0 + scale * (cx + 0.75), y0 + scale * (cy - sqrt(3) / 4)),
                    (x0 + scale * (cx + 0.75), y0 + scale * (cy + sqrt(3) / 4)),
                    (x0 + scale * (cx + 1.5),  y0 + scale * cy)]
        else:
            return [(x0 + scale * (cx + 2.25), y0 + scale * (cy - sqrt(3) / 4)),
                    (x0 + scale * (cx + 2.25), y0 + scale * (cy + sqrt(3) / 4)),
                    (x0 + scale * (cx + 1.5),  y0 + scale * cy)]
        
    def centerPoint(self, x0, y0, scale, originParity):
        p = self.getParity(originParity)
        return (x0 + scale * (3 * ((originParity + self.x + 2 * self.y) // 3) - 1.5 * self.y - originParity + p),
                y0 + scale * (sqrt(3) / 2 * self.y))
    
    def edgeNeighbors(self, originParity):
        p = self.getParity(originParity)
        if p == 0:
            return [KagomeCell(self.x + 1, self.y),
                    KagomeCell(self.x,     self.y + 1),
                    KagomeCell(self.x - 1, self.y + 1),
                    KagomeCell(self.x - 1, self.y),
                    KagomeCell(self.x,     self.y - 1),
                    KagomeCell(self.x + 1, self.y - 1)]
        elif p == 1:
            return [KagomeCell(self.x - 1, self.y),
                    KagomeCell(self.x,     self.y + 1),
                    KagomeCell(self.x + 1, self.y - 1)]
        else:
            return [KagomeCell(self.x + 1, self.y),
                    KagomeCell(self.x,     self.y - 1),
                    KagomeCell(self.x - 1, self.y + 1)]
        
    def getNumRotations(self, originParity):
        return 6
    
    def getWeight(self, originParity):
        return 1 if self.getParity(originParity) else 6
    
class PythagoreanCell(PolyformCell):
    def __add__(self, other):
        return PythagoreanCell(self.x + other.x, self.y + other.y)
    def __sub__(self, other):
        return PythagoreanCell(self.x - other.x, self.y - other.y)
    
    def rotateCCW(self, originParity):
        return PythagoreanCell(self.y, -self.x)

    def rotateCW(self, originParity):
        return PythagoreanCell(-self.y, self.x)

    def flip(self, originParity):
        return PythagoreanCell(self.x, self.y)
    
    def getParity(self, originParity):
        # 0 = large square, 1 = small square
        return (originParity + self.x + self.y) % 2
    
    def polyPoints(self, x0, y0, scale, originParity):
        p = self.getParity(originParity)
        cx, cy = self.centerPoint(x0, y0, scale, originParity)
        d = scale * (0.5 if p else 1)
        return [(cx + d, cy + d),
                (cx + d, cy - d),
                (cx - d, cy - d),
                (cx - d, cy + d)]
        
        
    def centerPoint(self, x0, y0, scale, originParity):
        return (x0 + scale * (1.5 * self.x - 0.5 * self.y), y0 + scale * (0.5 * self.x + 1.5 * self.y))
    
    def edgeNeighbors(self, originParity):
        p = self.getParity(originParity)
        if p == 0:
            return [PythagoreanCell(self.x + dx, self.y + dy) for dx, dy in [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]]
        else:
            return [PythagoreanCell(self.x + dx, self.y + dy) for dx, dy in [(1, 0), (0, 1), (-1, 0), (0, -1)]]
        
    def getNumRotations(self, originParity):
        return 4
    
    def getWeight(self, originParity):
        return 1 if self.getParity(originParity) else 4