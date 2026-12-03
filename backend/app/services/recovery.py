RULES={
 "paper":("Paper recycling","medium","Keep dry and remove food/oil contamination; verify local paper grade acceptance."),
 "cardboard":("Cardboard recycling","high","Flatten clean cardboard and keep it dry; reject heavily waxed/soiled pieces."),
 "plastic":("Plastic sorting and recycling","medium","Sort by resin/type where known; rinse and confirm local facility acceptance."),
 "glass":("Glass recycling","medium","Separate by color if the receiving facility requires it; handle safely."),
 "metal":("Metal recovery","high","Separate ferrous/non-ferrous metals where feasible and secure sharp edges."),
 "organic":("Composting / anaerobic digestion","high","Keep organics separate from dry recyclables; verify contamination level."),
 "trash":("Residual waste review","low","No recovery pathway is assumed; inspect composition before diversion."),
}
def recommend(category: str) -> dict:
    key=category.strip().lower()
    pathway,level,instructions=RULES.get(key,("Manual material review","unknown","Category is not mapped to a validated recovery rule; review before action."))
    return {"category":key,"pathway":pathway,"recoverability":level,"instructions":instructions,"rationale":"Rule-based suggestion only; local facility capability and contamination must be confirmed."}
