from cells import *

def distanceSquared(p1, p2):
    return (p1[0] - p2[0])**2 + (p1[1] - p2[1])**2

class Piece(object):
    '''
        Representation of a polyform made up of cells.
    '''
    def __init__(self, cells, centerParity=0):
        self.board = None
        self.pos = None
        self.cells = cells
        self.cellType = type(self.cells[0])
        self.centerParity = centerParity
        self.resetBaseBounds()
        self.updatePerimeter()

    def copy(self):
        '''
            Returns a deep copy of this piece.
        '''
        return Piece(self.cells[:], self.centerParity)

    def __eq__(self, other):
        '''
			Two pieces are considered equal if one piece can be flipped and/or rotated to match the other.
        '''
        if self.cellType != other.cellType or len(self.cells) != len(other.cells):
            return False
        
        # check perimeter before going cell by cell
        if self.perimeter != other.perimeter:
            return False
        
        otherCells = set(other.cells)
        matchCell = other.cells[0]
        for f in range(2):
            for r in range(matchCell.getNumRotations(other.centerParity)):
                # try matching each cell in this piece to the first cell in the other piece
                for cell in self.cells:
                    if matchCell.getParity(other.centerParity) == cell.getParity(self.centerParity) \
                       and set(c + (matchCell - cell) for c in self.cells) == otherCells:
                        # pieces match
                        # unflip and unrotate
                        if f:
                            self.flip()
                        for _ in range(r, 0, -1):
                            self.rotateCW()
                        return True
                self.rotateCCW()
            self.flip()
        return False
        

    def resetBaseBounds(self):
        '''
			Update the precalculated horizontal and vertical extent of this piece.
        '''
        baseCoords = []
        for cell in self.cells:
            baseCoords += cell.polyPoints(0, 0, 1, self.centerParity)

        self.baseMinX = min(coord[0] for coord in baseCoords)
        self.baseMinY = min(coord[1] for coord in baseCoords)
        self.baseMaxX = max(coord[0] for coord in baseCoords)
        self.baseMaxY = max(coord[1] for coord in baseCoords)

    def minX(self, scale):
        return self.baseMinX * scale
    def minY(self, scale):
        return self.baseMinY * scale
    def maxX(self, scale):
        return self.baseMaxX * scale
    def maxY(self, scale):
        return self.baseMaxY * scale
    
    def rotateCCW(self):
        '''
			Rotate this piece counterclockwise in place.
        '''
        self.cells = [cell.rotateCCW(self.centerParity) for cell in self.cells]
        self.centerParity = self.cellType.rotateParityCCW(self.centerParity)
        self.resetBaseBounds()
    def rotateCW(self):
        '''
			Rotate this piece clockwise in place.
        '''
        self.cells = [cell.rotateCW(self.centerParity) for cell in self.cells]
        self.centerParity = self.cellType.rotateParityCW(self.centerParity)
        self.resetBaseBounds()
    def flip(self):
        '''
			Flip this piece horizontally in place.
        '''
        self.cells = [cell.flip(self.centerParity) for cell in self.cells]
        self.centerParity = self.cellType.flipParity(self.centerParity)
        self.resetBaseBounds()

    def fits(self, board, pos):
        '''
            Returns True if this piece fits in the given board at the given position
            (matching the given position to the (0, 0) cell in this piece's coordinates).
            Returns False if it does not fit or if the position is invalid.
        '''
        try:
            return self.centerParity == board.getParity(pos) and all(board.spaces[pos + cell] is None for cell in self.cells)
        except KeyError:
            return False
    
    def place(self, board, pos):
        '''
            Place this piece on the given board at the given position.
        '''
        if self.centerParity == board.getParity(pos):
            for cell in self.cells:
                board.spaces[pos + cell] = self
            self.board = board
            self.pos = pos

    def lift(self):
        '''
            Remove this piece from the board it is on.
        '''
        if self.board:
            for cell in self.cells:
                self.board.spaces[self.pos + cell] = None
        self.board = None
        self.pos = None

    def neighboringCells(self):
        '''
			Returns a set of all of the cells that border this piece, 
            in this piece's coordinate system.
        '''
        out = set()
        for cell in self.cells:
            for neighbor in cell.edgeNeighbors(self.centerParity):
                if neighbor not in self.cells:
                    out.add(neighbor)
        return out

    def recenter(self):
        '''
			Move the center of this piece to the cell closest to its center of mass.
        '''
        # get piece center of mass
        cx, cy = 0.0, 0.0
        totalWeight = 0
        for cell in self.cells:
            x, y = cell.centerPoint(0, 0, 1, self.centerParity)
            weight = cell.getWeight(self.centerParity)
            cx += x * weight
            cy += y * weight
            totalWeight += weight
        cx /= totalWeight
        cy /= totalWeight

        # move center to cell closest to center of mass
        c = self.cells[0]
        d = distanceSquared(c.centerPoint(0, 0, 1, self.centerParity), (cx, cy))
        while True:
            for c2 in c.edgeNeighbors(self.centerParity):
                d2 = distanceSquared(c2.centerPoint(0, 0, 1, self.centerParity), (cx, cy))
                if d2 < d:
                    c = c2
                    d = d2
                    break
            else:
                break
        self.centerParity = c.getParity(self.centerParity)
        self.cells = [cell - c for cell in self.cells]
        self.resetBaseBounds()

    def updatePerimeter(self):
        '''
            Updates the total perimeter of the piece, relative to the length of an edge.
            The perimeter can then be accessed via the property `self.perimeter`.
        '''
        out = 0
        for cell in self.cells:
            for neighbor in cell.edgeNeighbors(self.centerParity):
                if neighbor not in self.cells:
                    out += 1
        self.perimeter = out
        return out
    
def piecesFromFile(filename, cellType=CartesianCell, solid='-', center='+', delim='*', empty_center='x'):
    '''
        Read a set of polyforms from a text file. 
    '''
    with open(filename, 'r') as f:
        out = []
        outCounts = []
        while True:
            pieceLines = []
            centerAt = (0, 0)
            fline = '\n'
            parity = 0
            count = 1
            while delim not in fline:
                fline = f.readline()
                # read cell type line
                if fline.startswith('cell type: '):
                    fline = fline.strip()
                    try:
                        cellType = globals()[fline[11:]]
                    except KeyError:
                        print(f'Unknown cell type: "{fline[11:]}"')
                        pass
                    continue
                # read piece center parity line
                elif fline.startswith(':'):
                    try:
                        parity = int(fline[1:])
                    except ValueError:
                        print(f'Could not read parity line: "{fline}"')
                        pass
                    continue
                # read piece count line
                elif fline.startswith('count: '):
                    try:
                        count = int(fline[7:])
                    except ValueError:
                        print(f'Could not read count line: "{fline}"')
                        pass
                    continue
                # read as normal piece line
                pieceLines.append(fline)
                if center in fline:
                    centerAt = (fline.index(center), len(pieceLines) - 1)
                if empty_center in fline:
                    centerAt = (fline.index(empty_center), len(pieceLines) - 1)
                if not fline:
                    return out, outCounts
            cells = []
            for y, line in enumerate(pieceLines):
                for x, c in enumerate(line):
                    if c == solid or c == center:
                        cells.append(cellType(x - centerAt[0], y - centerAt[1]))
            if cells:
                out.append(Piece(cells, parity))
                outCounts.append(count)

def savePiecesToFile(pieces, pieceCounts, filename, solid='-', center='+', delim='*', empty_center='x'):
    '''
		Save a set of polyforms to a text file.
    '''
    pieceType = type(pieces[0].cells[0])
    with open(filename, 'w') as f:
        f.write('cell type: ' + pieceType.__name__ + '\n')
        for piece, count in zip(pieces, pieceCounts):
            if count != 1:
                f.write(f'count: {count}\n')
            if piece.centerParity:
                f.write(f':{piece.centerParity}\n')
            minY = min(c.y for c in piece.cells)
            maxY = max(c.y for c in piece.cells)
            minX = min(c.x for c in piece.cells)
            maxX = max(c.x for c in piece.cells)
            for y in range(minY, maxY + 1):
                line = []
                for x in range(minX, maxX + 1):
                    if pieceType(x, y) in piece.cells:
                        if x == 0 and y == 0:
                            line.append(center)
                        else:
                            line.append(solid)
                    else:
                        if x == 0 and y == 0:
                            line.append(empty_center)
                        else:
                            line.append(' ')
                while line and line[-1] == ' ':
                    line.pop()
                f.write(''.join(line) + '\n')
            f.write(delim + '\n')
    

def expandPieces(pieces):
    '''
		Returns a list of pieces consisting of every piece that can be obtained by 
        adding a single bordering cell to one of the given pieces.
    '''
    expanded = []
    for piece in pieces:
        for cell in piece.cells:
            for addCell in cell.edgeNeighbors(piece.centerParity):
                if addCell not in piece.cells:
                    newPiece = Piece(piece.cells + [addCell], piece.centerParity)
                    if not any(newPiece == e for e in expanded):
                        newPiece.recenter()
                        expanded.append(newPiece)
                        print(len(expanded))
    print('Made expanded set of', len(expanded), 'pieces')
    return expanded

def polyabolos(n):
    '''
		Returns a list of all of the polyabolos with `n` tans.
    '''
    out = [Piece([QuarterSquareCell(0, 0), QuarterSquareCell(0, 1)])]
    for _ in range(n - 1):
        out = expandPieces(out)
        out = expandPieces(out)
        nxt = []
        for piece in out:
            # add piece to nxt if it is a valid polyabolo
            for cell in piece.cells:
                p = cell.getParity(piece.centerParity)
                k1 = QuarterSquareCell(cell.x, cell.y + [1, -1, -1, -1][p]) in piece.cells
                k2 = QuarterSquareCell(cell.x, cell.y + [3, 1, 1, -3][p]) in piece.cells
                opp = QuarterSquareCell(cell.x, cell.y + [2, 2, -2, -2][p]) in piece.cells
                if not ((opp and k1 and k2) or ((not opp) and (k1 ^ k2))):
                    break
            else:
                nxt.append(piece)
        out = nxt
        print(len(out), 'polyabolos of order', _ + 2)
    return out