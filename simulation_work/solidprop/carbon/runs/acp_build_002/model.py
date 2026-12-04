import json,os,traceback
r={'kind':'ACP native layup creation','models':[]}
try:
 cfg=json.load(open('parameters.json'))
 for npass in cfg['pass_counts']:
  tag='passes_'+str(npass)
  m=db.import_model(name=tag,path=os.path.join(os.getcwd(),'booster_reference.cdb'),format='ansys:cdb',convert_section_data=False,ignored_entities=['materials','shell_sections'],unit_system_type='mks',reference_surface_input_unit_system_type='mks')
  mat=m.material_data.create_material(name='T800_MAXHTE_assumed',ply_type='regular',**cfg['material_SI'])
  fab=m.material_data.create_fabric(name='Single_pass',material=mat,thickness=cfg['pass_thickness_m'])
  ros=m.create_rosette(name='Axial',origin=(0,0,0),dir1=(0,1,0),dir2=(1,0,0),rosette_type='PARALLEL')
  oss=m.create_oriented_selection_set(name='Cylinder',orientation_point=(.0714375,0,0),orientation_direction=(1,0,0),element_sets=list(m.element_sets.values()),rosettes=[ros])
  group=m.create_modeling_group(name='Winding')
  for i in range(npass):
   group.create_modeling_ply(name='Pass_'+str(i+1),ply_material=fab,ply_angle=54.73*(-1)**i,number_of_layers=1,oriented_selection_sets=[oss])
  m.update()
  m.save(tag+'.acph5');m.save_analysis_model(tag+'.cdb');m.save_apdl_commands(tag+'_layup.inp');m.save_layup(tag+'_layup.csv')
  r['models'].append({'name':tag,'passes':npass,'total_thickness_m':npass*cfg['pass_thickness_m'],'unit_system':str(m.unit_system)})
 r['passed']=True
except: r['passed']=False;r['error']=traceback.format_exc()
json.dump(r,open('receipt.json','w'),indent=2)
