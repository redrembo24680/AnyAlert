# UML-діаграми Photovision (PlantUML)

Вихідники діаграм зі звіту. Рендер (потрібна Java і `plantuml.jar` у `tools/`):

```bash
java -jar tools/plantuml.jar -charset UTF-8 -tpng -Sdpi=150 -o png *.puml
```

`common.iuml` вмикає layout `smetana`, тому Graphviz не потрібен.
Готові зображення лежать у `report/diagrams/*.png`.
