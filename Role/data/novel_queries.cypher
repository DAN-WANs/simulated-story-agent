// 在 Neo4j Browser 中先切换到小说库：:use shadowgarden
// 切回医疗知识图谱：:use neo4j

// 1. 总览：所有节点与关系
MATCH (n:Novel)-[r]->(m)
RETURN n, r, m LIMIT 100;

// 2. 查某个人物的全部关系（把名字换成想查的角色）
MATCH (a {name: '席德·卡盖诺'})-[r]->(b)
RETURN a.name AS 起点, r.label AS 关系, b.name AS 终点;

// 3. 谁属于暗影庭园
MATCH (p:Character)-[:MEMBER_OF]->(f:Faction {name: '暗影庭园'})
RETURN p.name AS 成员, p.role AS 职责;

// 4. 两跳关系：席德 -> 暗影庭园 -> 其它成员
MATCH (a {name: '席德·卡盖诺'})-[r1]->(f {name: '暗影庭园'})<-[r2]-(p)
RETURN a.name, r1.label, f.name, r2.label, p.name;

// 5. 人物之间的亲属 / 敌对 / 师徒关系
MATCH (a:Character)-[r]->(b:Character)
WHERE type(r) IN ['FAMILY_OF', 'OPPOSES', 'MENTOR_OF', 'MENTORED_BY', 'BETROTHED_TO', 'ALLY_OF', 'LOYAL_TO']
RETURN a.name, r.label, b.name;

// 6. 按事件查参与者与地点
MATCH (p)-[r]->(e:Event {name: '深红高塔与噬血女王'})
RETURN p.name, r.label;

// 7. 查某势力的所有关联
MATCH (a)-[r]->(f:Faction {name: '迪亚布罗斯教团'})
RETURN a.name, r.label, labels(a);

// 8. 统计各类实体数量
MATCH (n:Novel)
RETURN labels(n) AS 类型, count(n) AS 数量 ORDER BY 数量 DESC;

// 9. 全部原著名台词（中二语录）
MATCH (q:Quote)
RETURN q.category AS 类别, q.title AS 标题, q.text AS 台词, q.source AS 出处;

// 10. 暗影念过的台词与对应名场面
MATCH (a {name: '暗影'})-[:SPEAKS]->(q:Quote)
OPTIONAL MATCH (q)-[:FROM_EVENT]->(e:Event)
RETURN q.title AS 台词标题, q.text AS 台词, e.name AS 名场面;
