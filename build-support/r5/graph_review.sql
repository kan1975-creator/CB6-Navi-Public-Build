-- Structural connectivity is not legal turn authorization.
CREATE VIEW residual_unverified_turns AS SELECT * FROM residual_graph_edge WHERE evidence='shared_joint_turn_restrictions_unverified';
CREATE VIEW residual_disconnected AS SELECT * FROM residual_graph_review WHERE components<>1;
