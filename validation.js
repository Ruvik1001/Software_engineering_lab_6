// MongoDB schema validation for LAB_4 (variant 10).
// Applied on first init via docker-compose volume mount.

const planner = db.getSiblingDB("planner");

// Collections (idempotent).
const names = planner.getCollectionNames();
if (!names.includes("users")) planner.createCollection("users");
if (!names.includes("goals")) planner.createCollection("goals");
if (!names.includes("tasks")) planner.createCollection("tasks");
if (!names.includes("counters")) planner.createCollection("counters");

// Indexes for contract stability (integer ids).
planner.users.createIndex({ login: 1 }, { unique: true });
planner.users.createIndex({ id: 1 }, { unique: true });
planner.goals.createIndex({ id: 1 }, { unique: true });
planner.goals.createIndex({ owner_id: 1, id: 1 });
planner.tasks.createIndex({ id: 1 }, { unique: true });
planner.tasks.createIndex({ goal_id: 1, owner_id: 1, id: 1 });

// Validation (minimum one collection required by assignment).
// We validate tasks because they have the richest structure.
planner.runCommand({
  collMod: "tasks",
  validator: {
    $jsonSchema: {
      bsonType: "object",
      required: ["id", "goal_id", "owner_id", "title", "status", "created_at"],
      additionalProperties: true,
      properties: {
        id: { bsonType: "int", minimum: 1 },
        goal_id: { bsonType: "int", minimum: 1 },
        owner_id: { bsonType: "int", minimum: 1 },
        title: { bsonType: "string", minLength: 1, maxLength: 200 },
        status: { enum: ["new", "in_progress", "done"] },
        created_at: { bsonType: "date" },
        due_at: { bsonType: ["date", "null"] },
        tags: {
          bsonType: "array",
          items: { bsonType: "string", minLength: 1, maxLength: 32 },
          maxItems: 10,
        },
        meta: {
          bsonType: "object",
          additionalProperties: true,
        },
      },
    },
  },
  validationLevel: "strict",
  validationAction: "error",
});

