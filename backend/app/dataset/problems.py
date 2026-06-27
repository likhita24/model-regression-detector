from app.models.schemas import Problem, TestCase

PROBLEMS: list[Problem] = [
    # ── Easy ─────────────────────────────────────────────────────────────────
    Problem(
        id="fizzbuzz",
        title="FizzBuzz",
        difficulty="easy",
        description=(
            "Write a function `fizzbuzz(n)` that returns a list of strings for numbers 1 to n. "
            "For multiples of 3 return 'Fizz', for multiples of 5 return 'Buzz', "
            "for multiples of both return 'FizzBuzz', otherwise return the number as a string."
        ),
        function_signature="def fizzbuzz(n: int) -> list[str]:",
        test_cases=[
            TestCase(input="fizzbuzz(5)", expected_output="['1', '2', 'Fizz', '4', 'Buzz']"),
            TestCase(input="fizzbuzz(15)", expected_output="['1', '2', 'Fizz', '4', 'Buzz', 'Fizz', '7', '8', 'Fizz', 'Buzz', '11', 'Fizz', '13', '14', 'FizzBuzz']"),
            TestCase(input="fizzbuzz(1)", expected_output="['1']"),
        ],
    ),
    Problem(
        id="palindrome",
        title="Palindrome Check",
        difficulty="easy",
        description=(
            "Write a function `is_palindrome(s)` that returns True if the string is a palindrome "
            "(reads the same forwards and backwards), ignoring spaces and case. Return False otherwise."
        ),
        function_signature="def is_palindrome(s: str) -> bool:",
        test_cases=[
            TestCase(input='is_palindrome("racecar")', expected_output="True"),
            TestCase(input='is_palindrome("A man a plan a canal Panama")', expected_output="True"),
            TestCase(input='is_palindrome("hello")', expected_output="False"),
            TestCase(input='is_palindrome("Was it a car or a cat I saw")', expected_output="True"),
        ],
    ),
    Problem(
        id="fibonacci",
        title="Fibonacci Sequence",
        difficulty="easy",
        description=(
            "Write a function `fibonacci(n)` that returns the nth Fibonacci number (0-indexed). "
            "fibonacci(0) = 0, fibonacci(1) = 1, fibonacci(2) = 1, fibonacci(3) = 2, etc."
        ),
        function_signature="def fibonacci(n: int) -> int:",
        test_cases=[
            TestCase(input="fibonacci(0)", expected_output="0"),
            TestCase(input="fibonacci(1)", expected_output="1"),
            TestCase(input="fibonacci(7)", expected_output="13"),
            TestCase(input="fibonacci(10)", expected_output="55"),
        ],
    ),

    # ── Medium ────────────────────────────────────────────────────────────────
    Problem(
        id="two_sum",
        title="Two Sum",
        difficulty="medium",
        description=(
            "Write a function `two_sum(nums, target)` that returns the indices of the two numbers "
            "in the list that add up to the target. Return them as a sorted list [i, j] where i < j. "
            "Assume exactly one solution exists."
        ),
        function_signature="def two_sum(nums: list[int], target: int) -> list[int]:",
        test_cases=[
            TestCase(input="two_sum([2, 7, 11, 15], 9)", expected_output="[0, 1]"),
            TestCase(input="two_sum([3, 2, 4], 6)", expected_output="[1, 2]"),
            TestCase(input="two_sum([3, 3], 6)", expected_output="[0, 1]"),
        ],
    ),
    Problem(
        id="valid_parentheses",
        title="Valid Parentheses",
        difficulty="medium",
        description=(
            "Write a function `is_valid(s)` that returns True if the input string containing only "
            "'(', ')', '{', '}', '[', ']' is valid. A string is valid if open brackets are closed "
            "by the same type and in the correct order."
        ),
        function_signature="def is_valid(s: str) -> bool:",
        test_cases=[
            TestCase(input='is_valid("()")', expected_output="True"),
            TestCase(input='is_valid("()[]{}")', expected_output="True"),
            TestCase(input='is_valid("(]")', expected_output="False"),
            TestCase(input='is_valid("([)]")', expected_output="False"),
            TestCase(input='is_valid("{[]}")', expected_output="True"),
        ],
    ),
    Problem(
        id="max_subarray",
        title="Maximum Subarray Sum",
        difficulty="medium",
        description=(
            "Write a function `max_subarray(nums)` that finds the contiguous subarray "
            "(containing at least one number) which has the largest sum and returns its sum. "
            "Use Kadane's algorithm."
        ),
        function_signature="def max_subarray(nums: list[int]) -> int:",
        test_cases=[
            TestCase(input="max_subarray([-2,1,-3,4,-1,2,1,-5,4])", expected_output="6"),
            TestCase(input="max_subarray([1])", expected_output="1"),
            TestCase(input="max_subarray([5,4,-1,7,8])", expected_output="23"),
            TestCase(input="max_subarray([-1,-2,-3])", expected_output="-1"),
        ],
    ),

    # ── Hard ──────────────────────────────────────────────────────────────────
    Problem(
        id="lcs",
        title="Longest Common Subsequence",
        difficulty="hard",
        description=(
            "Write a function `lcs(text1, text2)` that returns the length of the longest common "
            "subsequence of two strings. A subsequence is a sequence derived from another string "
            "by deleting some characters without changing the order of the remaining characters."
        ),
        function_signature="def lcs(text1: str, text2: str) -> int:",
        test_cases=[
            TestCase(input='lcs("abcde", "ace")', expected_output="3"),
            TestCase(input='lcs("abc", "abc")', expected_output="3"),
            TestCase(input='lcs("abc", "def")', expected_output="0"),
            TestCase(input='lcs("ezupkr", "ubmrapg")', expected_output="2"),
        ],
    ),
    Problem(
        id="merge_intervals",
        title="Merge Intervals",
        difficulty="hard",
        description=(
            "Write a function `merge_intervals(intervals)` that merges all overlapping intervals "
            "and returns a list of the non-overlapping intervals. Each interval is a list [start, end]."
        ),
        function_signature="def merge_intervals(intervals: list[list[int]]) -> list[list[int]]:",
        test_cases=[
            TestCase(input="merge_intervals([[1,3],[2,6],[8,10],[15,18]])", expected_output="[[1, 6], [8, 10], [15, 18]]"),
            TestCase(input="merge_intervals([[1,4],[4,5]])", expected_output="[[1, 5]]"),
            TestCase(input="merge_intervals([[1,4],[2,3]])", expected_output="[[1, 4]]"),
        ],
    ),
]

PROBLEM_MAP: dict[str, Problem] = {p.id: p for p in PROBLEMS}


def get_all_problems() -> list[Problem]:
    return PROBLEMS


def get_problem(problem_id: str) -> Problem | None:
    return PROBLEM_MAP.get(problem_id)
