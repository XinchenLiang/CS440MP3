from abc import ABC, abstractmethod
import copy # NOTE: you may want to use copy when creating neighbors for EightPuzzle...
from typing import List


# NOTE: using this global index means that if we solve multiple 
#       searches consecutively the index doesn't reset to 0...
from itertools import count
global_index = count()

# TODO(III, IV): You should read through this abstract class.
#                Your search implementation must work with this API.
#                Specifically, your search will need to call is_goal() and generate_successors().
class SearchState(ABC):
    """Abstract base class for all search states"""
    def __init__(self, current_state, target_state, path_cost=0, enable_heuristic=True):
        self.current_state = current_state
        self.target_state = target_state
        # Unique identifier for tie-breaking in priority queue
        self.creation_order = next(global_index)
        # g(n) - actual cost from start to current state
        self.path_cost = path_cost
        self.enable_heuristic = enable_heuristic
        if enable_heuristic:
            self.heuristic_value = self.calculate_heuristic()
        else:
            self.heuristic_value = 0

    # Generate all valid successor states from current state
    @abstractmethod
    def generate_successors(self):
        pass
    
    # Check if current state satisfies goal condition
    @abstractmethod
    def goal_test(self):
        pass
    
    # Calculate heuristic estimate h(n) from current state to goal
    @abstractmethod
    def calculate_heuristic(self):
        pass

    # The "less than" method ensures that states are comparable
    #   meaning we can place them in a priority queue
    # You should compare states based on f = g + h = self.path_cost + self.h
    # Return True if self is less than other
    @abstractmethod
    def __lt__(self, other):
        # NOTE: if the two states (self and other) have the same f value, tiebreak using creation_order as below
        # so that the state created later is considered "less than" the one created earlier
        if self.creation_order > other.creation_order:
            return True

    # Hash function for visited state tracking
    @abstractmethod
    def __hash__(self):
        pass
    
    # Equality check for state comparison
    @abstractmethod
    def __eq__(self, other_state):
        pass
    
# LightsOut ------------------------------------------------------------------------------------------------

# State: List[List[{0, 1}]] of size m * n
# Goal: List[List[{0}]] of size m * n (all lights turn off)
class LightsOutState(SearchState):
    def __init__(self, state, goal, path_cost, enable_heuristic, cross_pattern=False):
        self.cross_pattern = cross_pattern
        super().__init__(state, goal, path_cost, enable_heuristic)

    # Helper function to check if a 2d index is a valid location in puzzle grid
    def _in_bounds(self, loc):
        if loc[0] < 0 or loc[0] > len(self.current_state)-1 or loc[1] < 0 or loc[1] > len(self.current_state[0])-1:
            return False
        return True
    
    # TODO(III): implement this method
    def generate_successors(self) -> List[SearchState]:
        nbr_states = []
        # NOTE: For reproducible tie-breaking, please add neighbors in row-major order.
        # For instance, you should toggle (0,0) first, then (0,1), ..., then (0,n-1), then (1,0), etc.
        rows = len(self.current_state)
        cols = len(self.current_state[0])
        
        for row in range(rows):
            for column in range(cols):
                new_state = copy.deepcopy(self.current_state)
                
                new_state[row][column] = 1 - new_state[row][column]
                
                if not self.cross_pattern:
                    for dr,dc in [(-1,0),(1,0),(0,-1),(0,1)]:
                        new_row,new_column = row + dr,column + dc
                        if self._in_bounds((new_row,new_column)):
                            new_state[new_row][new_column] = 1 - new_state[new_row][new_column]
                            
                else:
                    for dr,dc in [(-1,-1),(-1,1),(1,-1),(1,1)]:
                        new_row, new_column = row + dr, column + dc
                        if self._in_bounds((new_row,new_column)):
                            new_state[new_row][new_column] = 1 - new_state[new_row][new_column]
                successor = LightsOutState(
                    state = new_state,
                    goal = self.target_state,
                    path_cost = self.path_cost + 1,
                    enable_heuristic= self.enable_heuristic,
                    cross_pattern = self.cross_pattern
                )
                nbr_states.append(successor)
        return nbr_states

    def goal_test(self):
        # In python "==" performs deep list equality checking, so this works as desired
        return self.current_state == self.target_state
    
    # Convert state to tuples.
    def __hash__(self):
        return hash(self.__str__())
    def __eq__(self, other):
        return self.current_state == other.current_state

    # TODO(III): implement this method
    def calculate_heuristic(self):
        # The heuristic we use is the number of lights that are on divided by 5.
        count_on = 0
        for row in self.current_state:
            for cell in row:
                if cell == 1:
                    count_on += 1
        if self.cross_pattern:
            return count_on / 5.0
        else:
            return count_on

    # TODO(III): implement this method
    def __lt__(self, other):    
        # You should return True if the current state has a lower g + h value than "other"
        # If they have the same value then you should use creation_order to decide which is smaller
        f_self = self.path_cost + self.heuristic_value
        f_other = other.path_cost + other.heuristic_value
        if f_self < f_other:
            return True
        elif f_self > f_other:
            return False
        else:
            return self.creation_order > other.creation_order
    
    # str and repr just make output more readable when your print out states
    def __str__(self):
        return str(self.current_state)
    def __repr__(self):
        return "\n".join([" ".join([str(c) for c in row]) for row in self.current_state])

# EightPuzzle ------------------------------------------------------------------------------------------------

# TODO(IV): implement this method (also need it for the next homework)
# Manhattan distance between two points (a=(a1,a2), b=(b1,b2))
def grid_distance(a, b):
    return abs(a[0] - b[0]) + abs(a[1]-b[1])

class EightPuzzleState(SearchState):
    def __init__(self, state, goal, path_cost, enable_heuristic, zero_loc):
        '''
        state: 3x3 array of integers 0-8
        goal: 3x3 goal array, default is np.arange(9).reshape(3,3).tolist()
        zero_loc: an additional helper argument indicating the 2d index of 0 in state, you do not have to use it
        '''
        # NOTE: SearchState constructor does not take zero_loc
        super().__init__(state, goal, path_cost, enable_heuristic)
        self.zero_loc = zero_loc
    
    # TODO(IV): implement this method
    def generate_successors(self):
        '''
        Return: a list of EightPuzzleState
        '''
        nbr_states = []
        # NOTE: There are *up to 4* possible neighbors and the order you add them matters for tiebreaking
        #   Please add them in the following order: [below, left, above, right], where for example "below" 
        #   corresponds to moving the empty tile down (moving the tile below the empty tile up)
        rows,cols = 3,3
        row,column = self.zero_loc
        directions = [(1,0),(0,-1),(-1,0),(0,1)]
        direction_name = ["below","left","above","right"]
        
        for (deltarows,deltacolumns) in directions:
            new_row,new_column = row + deltarows,column + deltacolumns
            if 0 <= new_row < rows and 0 <= new_column < cols:
                new_state = copy.deepcopy(self.current_state)
                
                new_state[row][column], new_state[new_row][new_column] = new_state[new_row][new_column],new_state[row][column]
                
                new_zero_loc = (new_row,new_column)
                
                successor = EightPuzzleState(
                    state=new_state,
                    goal=self.target_state,
                    path_cost=self.path_cost + 1,
                    enable_heuristic=self.enable_heuristic,
                    zero_loc=new_zero_loc
                )
                nbr_states.append(successor)
        return nbr_states

    # Checks if goal has been reached
    def goal_test(self):
        # In python "==" performs deep list equality checking, so this works as desired
        return self.current_state == self.target_state
    
    # Can't hash a list, so first flatten the 2d array and then turn into tuple
    def __hash__(self):
        return hash(tuple([item for sublist in self.current_state for item in sublist]))
    def __eq__(self, other):
        return self.current_state == other.current_state
    
    # TODO(IV): implement this method
    def calculate_heuristic(self):
        total = 0
        # NOTE: There is more than one possible heuristic, 
        #       please implement the Manhattan heuristic, as described in the MP instructions
        for row in range(3):
            for column in range(3):
                tile = self.current_state[row][column]
                if tile == 0:
                    continue
                
                goal_position = None
                for goal_row in range(3):
                    for goal_column in range(3):
                        if self.target_state[goal_row][goal_column] == tile:
                            goal_position = (goal_row,goal_column)
                            break
                    if goal_position is not None:
                        break
                if goal_position is None:
                    raise ValueError(f"Tile {tile} not found in goal state")
                total += grid_distance((row,column),goal_position)
        return total
    
    # TODO(IV): implement this method
    # Hint: it should be identical to what you wrote in WordLadder.__lt__(self, other)
    def __lt__(self, other):
        f_self = self.path_cost + self.heuristic_value
        f_other = other.path_cost + other.heuristic_value
        if f_self != f_other:
            return f_self < f_other
        else:
            return self.creation_order > other.creation_order

    # str and repr just make output more readable when you print out states
    def __str__(self):
        return str(self.current_state)
    def __repr__(self):
        return "\n".join([" ".join([str(c) for c in row]) for row in self.current_state])
    
