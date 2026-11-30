"""Measures top-1 / top-3 retrieval accuracy. REPLACE these with your own queries (ask friends to write some)."""
from search import Index
TESTS = [
 ("total sales amount is double what it should be after joining another table", "KB-001"),
 ("sum looks inflated when I join addresses", "KB-001"),
 ("searching for customers with no email returns nothing", "KB-002"),
 ("comparison with null never true", "KB-002"),
 ("not in subquery returns zero rows but customers without orders exist", "KB-003"),
 ("count of customers who never ordered shows zero", "KB-003"),
 ("report is missing customers who never placed an order", "KB-004"),
 ("left join versus inner join dropped records", "KB-004"),
 ("error misuse of aggregate function count in where clause", "KB-005"),
 ("how to filter groups having more than one order", "KB-005"),
 ("cannot insert customer unique constraint failed on email", "KB-006"),
 ("duplicate email insert fails already exists", "KB-006"),
 ("foreign key constraint failed when adding an order", "KB-007"),
 ("inserting child row before parent exists", "KB-007"),
 ("query on orders by customer is very slow full table scan", "KB-008"),
 ("how to speed up lookup with an index", "KB-008"),
 ("ambiguous column name id after join", "KB-009"),
 ("which table does the id column belong to error", "KB-009"),
 ("database is locked when two users write", "KB-010"),
 ("busy timeout concurrent write lock", "KB-010"),
]
ix = Index(); t1 = t3 = 0
for q, exp in TESTS:
    ids = [d["id"] for _, d in ix.search(q, 3)]
    t1 += ids[0] == exp; t3 += exp in ids
    if exp not in ids: print("MISS:", q, "->", ids)
n = len(TESTS)
print(f"Top-1: {t1}/{n} = {t1/n:.0%} | Top-3: {t3}/{n} = {t3/n:.0%}")
