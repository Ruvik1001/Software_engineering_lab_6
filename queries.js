// MongoDB queries for LAB_4 (variant 10).
// Run inside mongosh:  mongosh "mongodb://localhost:27018" < queries.js

const planner = db.getSiblingDB("planner");

// CREATE
planner.users.insertOne({
  id: NumberInt(1001),
  login: "new.user@example.com",
  password_hash: "bcrypt-hash-here",
  first_name: "New",
  last_name: "User",
  created_at: new Date(),
});

planner.goals.insertOne({
  id: NumberInt(2001),
  owner_id: NumberInt(1001),
  title: "Learn MongoDB",
  tags: ["study", "db"],
  created_at: new Date(),
  stats: { priority: 3, progress: 0 },
});

planner.tasks.insertOne({
  id: NumberInt(3001),
  goal_id: NumberInt(2001),
  owner_id: NumberInt(1001),
  title: "Read official docs",
  status: "new",
  created_at: new Date(),
  due_at: null,
  tags: ["mongo"],
  meta: { estimate_hours: 2 },
});

// READ (operators: $eq, $ne, $gt, $lt, $in, $and, $or)
planner.users.find({ login: { $eq: "new.user@example.com" } }, { _id: 0, password_hash: 0 });

planner.users.find(
  {
    $or: [
      { first_name: { $regex: "new", $options: "i" } },
      { last_name: { $regex: "user", $options: "i" } },
    ],
  },
  { _id: 0, password_hash: 0 }
);

planner.goals.find(
  { $and: [{ owner_id: { $in: [NumberInt(1), NumberInt(2), NumberInt(1001)] } }, { id: { $gt: NumberInt(1) } }] },
  { _id: 0 }
).sort({ id: 1 });

planner.tasks.find(
  { goal_id: NumberInt(2001), status: { $ne: "done" } },
  { _id: 0 }
);

planner.tasks.find(
  { id: { $gt: NumberInt(0), $lt: NumberInt(9999) }, status: { $in: ["new", "in_progress"] } },
  { _id: 0 }
);

// UPDATE
planner.tasks.updateOne(
  { id: NumberInt(3001), owner_id: NumberInt(1001) },
  { $set: { status: "done" } }
);

planner.goals.updateOne(
  { id: NumberInt(2001) },
  { $set: { "stats.progress": 20 }, $addToSet: { tags: "important" } }
);

// Array ops: $push, $pull, $addToSet
planner.tasks.updateOne({ id: NumberInt(3001) }, { $push: { tags: "reading" } });
planner.tasks.updateOne({ id: NumberInt(3001) }, { $pull: { tags: "reading" } });
planner.tasks.updateOne({ id: NumberInt(3001) }, { $addToSet: { tags: "mongo" } });

// DELETE
planner.tasks.deleteOne({ id: NumberInt(3001), owner_id: NumberInt(1001) });

// Aggregation pipeline (optional): tasks by status for a goal
planner.tasks.aggregate([
  { $match: { goal_id: NumberInt(2001) } },
  { $group: { _id: "$status", count: { $sum: 1 } } },
  { $project: { _id: 0, status: "$_id", count: 1 } },
  { $sort: { status: 1 } },
]);

// Validation test (should fail): missing required fields / wrong types
try {
  planner.tasks.insertOne({
    id: "not-an-int",
    goal_id: NumberInt(2001),
    owner_id: NumberInt(1001),
    title: "",
    status: "bad",
    created_at: "not-a-date",
  });
} catch (e) {
  print("Expected validation error:");
  print(e);
}

