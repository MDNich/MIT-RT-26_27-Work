import os,json,traceback
r={}
try:
 m=db.import_model(name='first_run',path=os.path.join(os.getcwd(),'booster_reference.cdb'),format='ansys:cdb',convert_section_data=False,ignored_entities=['materials','shell_sections'],unit_system_type='mks',reference_surface_input_unit_system_type='mks')
 r['model_methods']={n:str(getattr(m,n).__doc__) for n in dir(m) if any(x in n for x in ['write','save','update','serialize','create_modeling'])}
 r['material_methods']={n:str(getattr(m.material_data,n).__doc__) for n in ['create_material','create_fabric']}
 r['passed']=True
except: r['passed']=False;r['error']=traceback.format_exc()
with open('receipt.json','w') as f:json.dump(r,f,indent=2)
