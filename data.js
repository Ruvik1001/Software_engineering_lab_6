// Test data for LAB_4 (variant 10). >=10 documents per collection.
// Applied on first init via docker-compose volume mount.

const planner = db.getSiblingDB("planner");

// Reset (safe on first init; on existing volume you can run manually via mongosh).
planner.users.deleteMany({});
planner.goals.deleteMany({});
planner.tasks.deleteMany({});
planner.counters.deleteMany({});

planner.counters.insertMany([
  { _id: "users", seq: 10 },
  { _id: "goals", seq: 10 },
  { _id: "tasks", seq: 10 },
]);

planner.users.insertMany(
  Array.from({ length: 10 }, (_, i) => {
    const n = i + 1;
    return {
      id: NumberInt(n),
      login: `user${n}@example.com`,
      // demo123 for all users (bcrypt hash reused from LAB_3 test seed).
      password_hash: "$2b$10$4jk2GNhoLiB6EDMUaEP4kuear4sjujx8ZgZ/HLBfDl9R93TthQdWG",
      first_name: ["Alice", "Bob", "Carol", "Dave", "Eve", "Frank", "Grace", "Heidi", "Ivan", "Judy"][i],
      last_name: ["One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten"][i],
      created_at: new Date(Date.now() - n * 86400_000),
      profile: { timezone: "Europe/Moscow", preferences: { theme: n % 2 ? "dark" : "light" } },
    };
  })
);

planner.goals.insertMany(
  Array.from({ length: 10 }, (_, i) => {
    const n = i + 1;
    return {
      id: NumberInt(n),
      owner_id: NumberInt(((n - 1) % 3) + 1),
      title: `Goal ${n}: improve skill ${n}`,
      tags: ["study", "health", "work", "home"].slice(0, (n % 4) + 1),
      created_at: new Date(Date.now() - n * 3600_000),
      stats: { priority: n % 5, progress: Math.min(100, n * 9) },
    };
  })
);

planner.tasks.insertMany(
  Array.from({ length: 10 }, (_, i) => {
    const n = i + 1;
    const status = ["new", "in_progress", "done"][n % 3];
    return {
      id: NumberInt(n),
      goal_id: NumberInt(((n - 1) % 5) + 1),
      owner_id: NumberInt(((n - 1) % 3) + 1),
      title: `Task ${n}: do thing ${n}`,
      status,
      created_at: new Date(Date.now() - n * 600_000),
      due_at: n % 2 ? new Date(Date.now() + n * 3600_000) : null,
      tags: ["fastapi", "mongo", "clean-arch"].slice(0, (n % 3) + 1),
      meta: { estimate_hours: n, checklist: [{ title: "draft", done: n % 2 === 0 }] },
    };
  })
);

